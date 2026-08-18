"""Template engine: renders ``{{ variable }}`` placeholders in template files.

Design decisions:

* Only well-formed placeholders ``{{ identifier }}`` are replaced. Anything
  else (e.g. ``{{ x.y }}``, ``{{ }}``, or braces from a foreign syntax) is
  left untouched, so JavaScript / Vue / CSS content is never corrupted.
* A well-formed placeholder referencing an *unknown* variable raises
  :class:`TemplateContextError` — typos fail loudly instead of silently
  producing broken output.
* Binary files are detected (NUL byte in the first chunk) and copied as-is.
* Files listed in the template's ``no_render`` metadata are copied verbatim.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from pathlib import Path

VARIABLE_RE = re.compile(r"\{\{\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*\}\}")
_CHUNK_SIZE = 65536


class TemplateRenderError(Exception):
    """Base error for template rendering."""


class TemplateContextError(TemplateRenderError):
    """Raised when a placeholder references a variable missing from context."""


class TemplateEngine:
    """Render a whole template directory into a destination directory."""

    #: Variable names a template may rely on.
    BUILTIN_VARIABLES = ("project_name", "description", "author", "package_name")

    def __init__(self, variables: dict[str, str], no_render: Iterable[str] = ()) -> None:
        self.variables = dict(variables)
        self.no_render = set(no_render)

    # -- public API --------------------------------------------------------

    def render_dir(
        self,
        source: Path,
        destination: Path,
        *,
        exclude_dirs: Iterable[str] = (),
    ) -> int:
        """Render the ``source`` directory into ``destination``.

        Directory subtrees whose name is in ``exclude_dirs`` (e.g. optional
        fragments) are skipped. Returns the number of files written.
        """
        if not source.is_dir():
            raise TemplateRenderError(f"Template directory not found: {source}")
        excluded = set(exclude_dirs)
        destination.mkdir(parents=True, exist_ok=True)
        rendered = 0
        for path in sorted(source.rglob("*")):
            relative = path.relative_to(source)
            rendered_relative = self._render_path(relative)
            if any(part in excluded for part in rendered_relative.parts):
                continue
            if path.is_dir():
                (destination / rendered_relative).mkdir(parents=True, exist_ok=True)
                continue
            rendered += self._render_file(path, destination / rendered_relative)
        return rendered

    def _render_path(self, relative: Path) -> Path:
        """Render ``{{ variable }}`` inside directory/file names.

        Only path components containing a placeholder are touched.
        """
        if not any("{{" in part and "}}" in part for part in relative.parts):
            return relative
        return Path(*(self.render_text(part) for part in relative.parts))

    def render_text(self, text: str) -> str:
        """Render placeholders in a single string (no file I/O)."""
        def _replace(match: re.Match[str]) -> str:
            key = match.group(1)
            if key not in self.variables:
                raise TemplateContextError(
                    f"Unknown template variable: {{{{{key}}}}} "
                    f"(known: {', '.join(sorted(self.variables))})"
                )
            return self.variables[key]

        return VARIABLE_RE.sub(_replace, text)

    # -- internals ---------------------------------------------------------

    def _should_skip(self, relative: Path) -> bool:
        return any(relative.match(pattern) for pattern in self.no_render)

    def _render_file(self, source: Path, destination: Path) -> int:
        if self._should_skip(source) or _is_binary(source):
            _copy_verbatim(source, destination)
            return 0
        try:
            content = source.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            # Not binary per the heuristic but not UTF-8 either: copy as-is.
            _copy_verbatim(source, destination)
            return 0
        rendered = self.render_text(content)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(rendered, encoding="utf-8")
        _preserve_mode(source, destination)
        return 1


def _is_binary(path: Path) -> bool:
    """Cheap binary detection: NUL byte within the first chunk."""
    with path.open("rb") as fh:
        return b"\x00" in fh.read(_CHUNK_SIZE)


def _copy_verbatim(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(source.read_bytes())
    _preserve_mode(source, destination)


def _preserve_mode(source: Path, destination: Path) -> None:
    mode = source.stat().st_mode & 0o777
    destination.chmod(mode)