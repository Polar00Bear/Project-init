"""Tests for the template engine (variable rendering, binary safety)."""

from __future__ import annotations

from pathlib import Path

import pytest

from project_init.core.template_engine import (
    TemplateContextError,
    TemplateEngine,
    TemplateRenderError,
)


@pytest.fixture
def engine() -> TemplateEngine:
    return TemplateEngine(
        variables={"project_name": "my-api", "author": "Ada"}
    )


class TestRenderText:
    def test_replaces_known_variables(self, engine: TemplateEngine) -> None:
        assert (
            engine.render_text('{"name": "{{ project_name }}", "author": "{{ author }}"}')
            == '{"name": "my-api", "author": "Ada"}'
        )

    def test_unknown_variable_raises(self, engine: TemplateEngine) -> None:
        with pytest.raises(TemplateContextError, match="unknown_var"):
            engine.render_text("{{ unknown_var }}")

    def test_foreign_braces_left_untouched(self, engine: TemplateEngine) -> None:
        # JSX / Vue / CSS syntax must never be corrupted.
        text = "const a = { count };\n.style { color: red };\n{{ project_name }}"
        rendered = engine.render_text(text)
        assert "{ count }" in rendered
        assert ".style { color: red };" in rendered
        assert "my-api" in rendered

    def test_malformed_placeholders_untouched(self, engine: TemplateEngine) -> None:
        text = "{{ }} {{ not a var }} {{ x.y }}"
        assert engine.render_text(text) == text

    def test_repeated_variables(self, engine: TemplateEngine) -> None:
        rendered = engine.render_text("{{ project_name }}-{{ project_name }}")
        assert rendered == "my-api-my-api"

    def test_empty_context_variable(self) -> None:
        engine = TemplateEngine(variables={"author": ""})
        assert engine.render_text("[{{ author }}]") == "[]"


class TestRenderDir:
    def test_renders_multiple_files(self, tmp_path: Path, engine: TemplateEngine) -> None:
        source = tmp_path / "tpl"
        dest = tmp_path / "out"
        (source / "src").mkdir(parents=True)
        (source / "package.json").write_text('{"name": "{{ project_name }}"}')
        (source / "src" / "app.js").write_text("// {{ project_name }}")

        count = engine.render_dir(source, dest)
        assert count == 2
        assert (dest / "package.json").read_text() == '{"name": "my-api"}'
        assert (dest / "src" / "app.js").read_text() == "// my-api"

    def test_binary_file_copied_verbatim(self, tmp_path: Path, engine: TemplateEngine) -> None:
        source = tmp_path / "tpl"
        dest = tmp_path / "out"
        source.mkdir()
        binary = b"\x89PNG\r\n\x1a\n\x00\x00\x01{{ project_name }}"
        (source / "img.png").write_bytes(binary)

        engine.render_dir(source, dest)
        assert (dest / "img.png").read_bytes() == binary

    def test_no_render_files_copied_verbatim(self, tmp_path: Path) -> None:
        source = tmp_path / "tpl"
        dest = tmp_path / "out"
        source.mkdir()
        (source / "package-lock.json").write_text('{{ project_name }} verbatim')
        engine = TemplateEngine(
            variables={"project_name": "my-api"}, no_render=["package-lock.json"]
        )
        engine.render_dir(source, dest)
        assert (dest / "package-lock.json").read_text() == "{{ project_name }} verbatim"

    def test_exclude_dirs(self, tmp_path: Path, engine: TemplateEngine) -> None:
        source = tmp_path / "tpl"
        dest = tmp_path / "out"
        (source / "docker").mkdir(parents=True)
        (source / "docker" / "Dockerfile").write_text("FROM node")
        (source / "app.js").write_text("x")

        engine.render_dir(source, dest, exclude_dirs=("docker",))
        assert not (dest / "docker").exists()
        assert (dest / "app.js").exists()

    def test_directory_name_rendering(self, tmp_path: Path, engine: TemplateEngine) -> None:
        source = tmp_path / "tpl"
        dest = tmp_path / "out"
        (source / "src" / "{{ project_name }}").mkdir(parents=True)
        (source / "src" / "{{ project_name }}" / "App.java").write_text(
            "package {{ project_name }};"
        )

        engine.render_dir(source, dest)
        assert (dest / "src" / "my-api" / "App.java").read_text() == "package my-api;"

    def test_preserves_permissions(self, tmp_path: Path, engine: TemplateEngine) -> None:
        source = tmp_path / "tpl"
        dest = tmp_path / "out"
        source.mkdir()
        script = source / "run.sh"
        script.write_text("echo {{ project_name }}")
        script.chmod(0o755)

        engine.render_dir(source, dest)
        assert (dest / "run.sh").stat().st_mode & 0o777 == 0o755

    def test_missing_source_raises(self, tmp_path: Path, engine: TemplateEngine) -> None:
        with pytest.raises(TemplateRenderError, match="not found"):
            engine.render_dir(tmp_path / "missing", tmp_path / "out")

    def test_unknown_variable_propagates(self, tmp_path: Path, engine: TemplateEngine) -> None:
        source = tmp_path / "tpl"
        source.mkdir()
        (source / "f.txt").write_text("{{ nope }}")
        with pytest.raises(TemplateContextError):
            engine.render_dir(source, tmp_path / "out")