"""Filesystem operations with safety checks.

All destructive operations (removal of existing content) are explicit and
centralized here so the rest of the codebase never deletes a file silently.
"""

from __future__ import annotations

import shutil
from pathlib import Path


class FilesystemError(Exception):
    """Base error for filesystem operations."""


class DestinationExistsError(FilesystemError):
    """Raised when the target project directory already exists."""


class Filesystem:
    """Thin, safe wrapper around pathlib/shutil operations."""

    def create_dir(self, path: Path) -> None:
        """Create a directory (and parents) without failing if it exists."""
        path.mkdir(parents=True, exist_ok=True)

    def ensure_empty_target(self, path: Path, force: bool = False) -> None:
        """Check a target directory does not exist, unless ``force``.

        Raises :class:`DestinationExistsError` on conflict.
        """
        if path.exists() and not force:
            raise DestinationExistsError(
                f"Directory already exists: {path}\n"
                "Choose another name or destination, or use --force."
            )

    def remove(self, path: Path) -> None:
        """Remove a file or directory tree (explicit, deliberate call)."""
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        else:
            path.unlink(missing_ok=True)

    def copy_template(self, source: Path, target: Path) -> None:
        """Copy a template tree that was already rendered."""
        shutil.copytree(source, target, dirs_exist_ok=True)

    def write_text(self, path: Path, content: str) -> None:
        """Write a text file, creating parents."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def ensure_executable(self, path: Path) -> None:
        """Add owner-executable bit to a file (e.g. shell scripts)."""
        path.chmod(path.stat().st_mode | 0o100)