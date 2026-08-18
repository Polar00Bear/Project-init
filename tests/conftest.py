"""Shared fixtures for the test suite."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from project_init.core.registry import Registry


def write_template(
    root: Path,
    name: str,
    *,
    category: str = "backend",
    **metadata: object,
) -> Path:
    """Create a minimal template directory with the given metadata."""
    directory = root / category / name
    directory.mkdir(parents=True, exist_ok=True)
    defaults = {
        "name": name,
        "display_name": name.replace("-", " ").title(),
        "category": category,
        "language": "python",
        "framework": "test",
    }
    defaults.update(metadata)
    (directory / "template.yaml").write_text(
        yaml.safe_dump(defaults), encoding="utf-8"
    )
    return directory


@pytest.fixture
def templates_dir(tmp_path: Path) -> Path:
    """A templates root containing one simple backend template."""
    write_template(tmp_path, "demo-api", env_file=".env.example")
    src = tmp_path / "backend" / "demo-api" / "src"
    src.mkdir()
    (src / "main.py").write_text('NAME = "{{ project_name }}"\n', encoding="utf-8")
    (tmp_path / "backend" / "demo-api" / ".env.example").write_text(
        "NAME={{ project_name }}\n", encoding="utf-8"
    )
    (tmp_path / "backend" / "demo-api" / "logo.bin").write_bytes(b"\x00\x01\x02")
    return tmp_path


@pytest.fixture
def registry(templates_dir: Path) -> Registry:
    return Registry(templates_dir)