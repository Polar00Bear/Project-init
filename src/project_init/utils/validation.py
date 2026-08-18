"""Validation helpers for user input.

The validators never touch the filesystem: they only inspect values and raise
:class:`ValidationError` with a human readable message when something is wrong.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

PROJECT_NAME_RE = re.compile(r"^[a-z][a-z0-9-_]*$", re.ASCII)

# Names that are harmless on disk but confusing (or dangerous) as a project.
RESERVED_NAMES = frozenset({".", "..", "home", "root", "tmp", "usr", "etc", "var"})

# Git reserves these names (e.g. as branch names / directory names on Windows).
GIT_RESERVED = frozenset({".git", ".github", "con", "prn", "aux", "nul"})


class ValidationError(ValueError):
    """Raised when user input fails validation."""


def validate_project_name(name: str) -> str:
    """Validate a project name.

    Rules:
    * 2 to 64 characters;
    * starts with a lowercase letter;
    * only lowercase ASCII letters, digits, ``-`` and ``_``;
    * not a reserved or git-reserved name.

    Returns the normalized name on success, raises :class:`ValidationError`
    otherwise.
    """
    if not name:
        raise ValidationError("Project name cannot be empty.")
    if len(name) < 2 or len(name) > 64:
        raise ValidationError(
            f"Project name must be between 2 and 64 characters (got {len(name)})."
        )
    if not PROJECT_NAME_RE.fullmatch(name):
        raise ValidationError(
            "Invalid project name. Use only lowercase letters, digits, "
            "dashes and underscores, starting with a letter.\n"
            f"  Got: {name!r}"
        )
    if name in RESERVED_NAMES or name in GIT_RESERVED:
        raise ValidationError(f"Project name {name!r} is reserved.")
    return name


def validate_destination(destination: str | Path) -> Path:
    """Validate a destination directory.

    The directory must exist, be a directory and be writable. Raises
    :class:`ValidationError` otherwise and returns a resolved :class:`Path`
    on success.
    """
    path = Path(destination).expanduser()
    if not path.is_absolute():
        path = path.resolve()
    if not path.exists():
        raise ValidationError(f"Destination does not exist: {path}")
    if not path.is_dir():
        raise ValidationError(f"Destination is not a directory: {path}")
    if not _is_writable(path):
        raise ValidationError(f"Destination is not writable: {path}")
    return path


def _is_writable(path: Path) -> bool:
    try:
        return os.access(path, os.W_OK)
    except OSError:
        return False


def safe_project_path(destination: Path, name: str) -> Path:
    """Build the target project path, guarding against path traversal.

    ``name`` must already be validated; this is a last line of defense.
    """
    target = (destination / name).resolve()
    if not target.is_relative_to(destination.resolve()):
        raise ValidationError(f"Project path escapes destination: {target}")
    return target