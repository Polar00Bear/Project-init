"""Tests for template discovery and metadata parsing."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from project_init.core.registry import (
    Registry,
    RegistryError,
    TemplateMetadataError,
    TemplateNotFoundError,
)
from tests.conftest import write_template


class TestDiscovery:
    def test_discovers_templates(self, registry: Registry) -> None:
        templates = registry.list()
        assert [t.name for t in templates] == ["demo-api"]
        template = templates[0]
        assert template.category == "backend"
        assert template.source_dir is not None

    def test_list_filters_by_category(self, registry: Registry) -> None:
        assert registry.list("frontend") == []
        assert len(registry.list("backend")) == 1

    def test_categories_in_stable_order(self, tmp_path: Path) -> None:
        write_template(tmp_path, "a-backend")
        write_template(tmp_path, "b-frontend", category="frontend")
        write_template(tmp_path, "a-frontend", category="frontend")
        registry = Registry(tmp_path)
        assert registry.categories() == ["backend", "frontend"]

    def test_template_not_found(self, registry: Registry) -> None:
        with pytest.raises(TemplateNotFoundError, match="express-mvc"):
            registry.get("express-mvc")

    def test_missing_templates_dir(self, tmp_path: Path) -> None:
        with pytest.raises(RegistryError, match="does not exist"):
            Registry(tmp_path / "missing").list()

    def test_loads_install_commands(self, tmp_path: Path) -> None:
        write_template(tmp_path, "with-install", install=[["npm", "install"]])
        template = Registry(tmp_path).get("with-install")
        assert template.install_commands == (("npm", "install"),)

    def test_loads_components(self, tmp_path: Path) -> None:
        write_template(
            tmp_path,
            "stack",
            category="fullstack",
            components=["backend-a", "frontend-a"],
        )
        template = Registry(tmp_path).get("stack")
        assert template.components == ("backend-a", "frontend-a")
        assert template.is_fullstack


class TestInvalidMetadata:
    def test_missing_metadata_file(self, tmp_path: Path) -> None:
        directory = tmp_path / "backend" / "broken"
        directory.mkdir(parents=True)
        (directory / "app.js").write_text("x")
        registry = Registry(tmp_path)
        assert registry.list() == []
        invalid = registry.invalid()
        assert len(invalid) == 1
        assert invalid[0][0] == "broken"
        assert "template.yaml" in invalid[0][1]

    def test_invalid_yaml(self, tmp_path: Path) -> None:
        directory = tmp_path / "backend" / "broken"
        directory.mkdir(parents=True)
        (directory / "template.yaml").write_text("name: [unclosed")
        registry = Registry(tmp_path)
        assert registry.invalid()[0][0] == "broken"

    def test_missing_required_fields(self, tmp_path: Path) -> None:
        directory = tmp_path / "backend" / "broken"
        directory.mkdir(parents=True)
        (directory / "template.yaml").write_text(yaml.safe_dump({"name": "broken"}))
        assert Registry(tmp_path).list() == []

    def test_invalid_category(self, tmp_path: Path) -> None:
        directory = write_template(tmp_path, "broken", category="sideways")
        (directory / "template.yaml").unlink()
        (directory / "template.yaml").write_text(
            yaml.safe_dump(
                {
                    "name": "broken",
                    "display_name": "Broken",
                    "category": "sideways",
                }
            )
        )
        with pytest.raises(TemplateMetadataError):
            Registry(tmp_path).get("broken")

    @pytest.mark.parametrize(
        "field,value",
        [
            ("requires", "npm"),
            ("components", "api"),
            ("no_render", "*.min.js"),
            ("install", ["npm", "install"]),
            ("install", ["npm install"]),
            ("requires", [123]),
        ],
    )
    def test_malformed_sequence_metadata_rejected(
        self, tmp_path: Path, field: str, value: object
    ) -> None:
        write_template(tmp_path, "broken", **{field: value})
        registry = Registry(tmp_path)
        assert registry.list() == []
        invalid = registry.invalid()
        assert len(invalid) == 1
        assert invalid[0][0] == "broken"
        assert field in invalid[0][1]
        with pytest.raises(TemplateMetadataError, match=field):
            registry.get("broken")


class TestComponents:
    def test_components_of_resolves_sub_templates(self, tmp_path: Path) -> None:
        write_template(tmp_path, "backend-a")
        write_template(
            tmp_path,
            "stack",
            category="fullstack",
            components=["backend-a"],
        )
        registry = Registry(tmp_path)
        template = registry.get("stack")
        assert [c.name for c in registry.components_of(template)] == ["backend-a"]

    def test_components_of_missing_raises(self, tmp_path: Path) -> None:
        write_template(
            tmp_path,
            "stack",
            category="fullstack",
            components=["ghost"],
        )
        registry = Registry(tmp_path)
        with pytest.raises(TemplateNotFoundError):
            list(registry.components_of(registry.get("stack")))