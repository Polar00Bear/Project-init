"""Path resolution helpers."""

from __future__ import annotations

import os
from pathlib import Path

# Environment variable allowing users to point the registry at external
# templates without touching the Python code.
ENV_TEMPLATES_DIR = "PROJECT_INIT_TEMPLATES_DIR"

_PACKAGE_TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"


def get_templates_dir(override: str | Path | None = None) -> Path:
    """Resolve the templates root directory.

    Priority order:
    1. Explicit ``override`` (e.g. a CLI flag);
    2. the ``PROJECT_INIT_TEMPLATES_DIR`` environment variable;
    3. the templates shipped inside the installed package.
    """
    if override is not None:
        return Path(override).expanduser().resolve()
    env = os.environ.get(ENV_TEMPLATES_DIR)
    if env:
        return Path(env).expanduser().resolve()
    return _PACKAGE_TEMPLATES_DIR