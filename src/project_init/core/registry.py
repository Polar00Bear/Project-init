"""Template discovery: the registry turns ``templates/**/template.yaml``
files into :class:`~project_init.models.stack.Template` instances.

Adding a new template is as simple as dropping a folder with a valid
``template.yaml`` into the templates directory — no Python code to change.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import yaml

from project_init.models.stack import Template

TEMPLATE_METADATA_FILE = "template.yaml"


class RegistryError(Exception):
    """Base error for registry failures."""


class TemplateNotFoundError(RegistryError):
    """Raised when a template name cannot be resolved."""


class TemplateMetadataError(RegistryError):
    """Raised when a ``template.yaml`` file is missing or malformed."""


class Registry:
    """Discovers templates by scanning a templates directory.

    Usage::

        registry = Registry(templates_dir)
        template = registry.get("express-mvc")
    """

    def __init__(self, templates_dir: str | Path) -> None:
        self.templates_dir = Path(templates_dir)
        self._templates: dict[str, Template] | None = None
        self._invalid: dict[str, str] | None = None

    # -- public API --------------------------------------------------------

    def get(self, name: str) -> Template:
        """Return the template with the given name.

        Raises :class:`TemplateNotFoundError` when it does not exist and
        :class:`TemplateMetadataError` when the template is known but its
        metadata is invalid.
        """
        self._index()
        template = self._templates.get(name)
        if template is None:
            reason = self._invalid.get(name)
            if reason:
                raise TemplateMetadataError(f"Template {name!r} is invalid: {reason}")
            raise TemplateNotFoundError(
                f"Template {name!r} was not found. "
                f"Use 'project-init --list' to see the available templates."
            )
        return template

    def list(self, category: str | None = None) -> list[Template]:
        """Return all valid templates, optionally filtered by category.

        Template directories with broken metadata are skipped (see
        :meth:`invalid`).
        """
        templates = sorted(self._index().values(), key=lambda t: (t.category, t.name))
        if category is None:
            return templates
        return [t for t in templates if t.category == category]

    def categories(self) -> list[str]:
        """Return the distinct categories found, in stable order."""
        return list(dict.fromkeys(t.category for t in self.list()))

    def invalid(self) -> list[tuple[str, str]]:
        """Return ``(name, reason)`` of template directories that failed to load."""
        self._index()
        return sorted(self._invalid.items())

    # -- internals ---------------------------------------------------------

    def _index(self) -> dict[str, Template]:
        if self._templates is None:
            self._templates = self._build_index()
        return self._templates

    def _build_index(self) -> dict[str, Template]:
        if not self.templates_dir.is_dir():
            raise RegistryError(
                f"Templates directory does not exist: {self.templates_dir}"
            )
        index: dict[str, Template] = {}
        self._invalid = {}
        for directory in self._candidate_dirs():
            try:
                template = self._load(directory)
            except RegistryError as exc:
                self._invalid[directory.name] = str(exc)
                continue
            index[template.name] = template
        return index

    def _candidate_dirs(self) -> list[Path]:
        """Every directory containing a ``template.yaml``, one level deep
        below the templates root (e.g. ``templates/backend/express-mvc``)."""
        if not self.templates_dir.is_dir():
            return []
        candidates: list[Path] = []
        for category_dir in sorted(self.templates_dir.iterdir()):
            if not category_dir.is_dir() or category_dir.name.startswith("."):
                continue
            for entry in sorted(category_dir.iterdir()):
                if entry.is_dir() and not entry.name.startswith("."):
                    candidates.append(entry)
        return candidates

    def _load(self, directory: Path) -> Template:
        metadata_file = directory / TEMPLATE_METADATA_FILE
        if not metadata_file.is_file():
            raise TemplateMetadataError(
                f"missing {TEMPLATE_METADATA_FILE} in {directory}"
            )
        try:
            with metadata_file.open("r", encoding="utf-8") as fh:
                raw = yaml.safe_load(fh)
        except yaml.YAMLError as exc:
            raise TemplateMetadataError(
                f"invalid YAML in {metadata_file}: {exc}"
            ) from exc
        if not isinstance(raw, dict):
            raise TemplateMetadataError(
                f"template.yaml in {directory} must contain a mapping"
            )
        try:
            raw_install = raw.get("install", ())
            if not isinstance(raw_install, (list, tuple)):
                raise TemplateMetadataError(
                    f"field 'install' in {metadata_file} must be a sequence of commands"
                )
            install_commands = tuple(
                _string_list(command, "install", metadata_file)
                for command in raw_install
            )
            return Template(
                name=str(raw["name"]),
                display_name=str(raw["display_name"]),
                category=str(raw["category"]),
                language=str(raw.get("language", "")),
                framework=str(raw.get("framework", "")),
                architecture=str(raw.get("architecture", "")),
                description=str(raw.get("description", "")),
                requires=_string_list(raw.get("requires", ()), "requires", metadata_file),
                components=_string_list(
                    raw.get("components", ()), "components", metadata_file
                ),
                no_render=_string_list(raw.get("no_render", ()), "no_render", metadata_file),
                env_file=str(raw.get("env_file", "")),
                install_commands=install_commands,
                source_dir=directory,
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise TemplateMetadataError(
                f"invalid metadata in {metadata_file}: {exc}"
            ) from exc

    def components_of(self, template: Template) -> Iterable[Template]:
        """Resolve the sub-templates of a fullstack template."""
        return (self.get(name) for name in template.components)


def _string_list(value: object, field: str, metadata_file: Path) -> tuple[str, ...]:
    if not isinstance(value, (list, tuple)) or not all(
        isinstance(item, str) for item in value
    ):
        raise TemplateMetadataError(
            f"field {field!r} in {metadata_file} must be a sequence of strings"
        )
    return tuple(value)