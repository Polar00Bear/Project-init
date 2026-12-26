"""End-to-end tests through the Typer CLI (non-interactive mode)."""

from __future__ import annotations

import re
from pathlib import Path

from typer.testing import CliRunner

from project_init.cli.app import app
from project_init.utils.paths import get_templates_dir

runner = CliRunner()


def test_version() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert "project-init" in result.stdout


def test_help() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    # Rich splits "--option" across ANSI styles when CI forces colors.
    output = re.sub(r"\x1b\[[0-9;]*m", "", result.stdout)
    assert "--template" in output
    assert "--list" in output


def test_list_shows_bundled_templates() -> None:
    result = runner.invoke(app, ["--list"])
    assert result.exit_code == 0
    assert "express-mvc" in result.stdout
    assert "fastapi-layered" in result.stdout
    assert "springboot-layered" in result.stdout
    assert "react" in result.stdout
    assert "express-react" in result.stdout


def test_generate_non_interactive(tmp_path: Path) -> None:
    result = runner.invoke(
        app,
        ["--template", "vanilla", "--name", "cli-app", "--destination", str(tmp_path)],
    )
    assert result.exit_code == 0, result.output
    assert (tmp_path / "cli-app" / "index.html").is_file()
    assert "Project created successfully" in result.stdout


def test_generate_with_options(tmp_path: Path) -> None:
    result = runner.invoke(
        app,
        [
            "--template", "express-mvc",
            "--name", "api-cli",
            "--destination", str(tmp_path),
            "--git",
            "--env",
            "--no-tests",
        ],
    )
    assert result.exit_code == 0, result.output
    assert (tmp_path / "api-cli" / ".env").is_file()
    assert (tmp_path / "api-cli" / ".git").is_dir()
    assert not (tmp_path / "api-cli" / "tests").exists()


def test_generate_requires_name_with_template(tmp_path: Path) -> None:
    result = runner.invoke(
        app, ["--template", "vanilla", "--destination", str(tmp_path)]
    )
    assert result.exit_code == 1
    assert "--name is required" in result.stdout


def test_unknown_template_fails_gracefully(tmp_path: Path) -> None:
    result = runner.invoke(
        app,
        ["--template", "does-not-exist", "--name", "myapp", "--destination", str(tmp_path)],
    )
    assert result.exit_code == 1
    assert "was not found" in result.stdout
    assert "Traceback" not in result.stdout


def test_invalid_project_name_fails_gracefully(tmp_path: Path) -> None:
    result = runner.invoke(
        app,
        ["--template", "vanilla", "--name", "Bad Name!", "--destination", str(tmp_path)],
    )
    assert result.exit_code == 1
    assert "Invalid project name" in result.stdout
    assert "Traceback" not in result.stdout


def test_existing_target_fails_gracefully(tmp_path: Path) -> None:
    target = tmp_path / "taken"
    target.mkdir()
    result = runner.invoke(
        app,
        ["--template", "vanilla", "--name", "taken", "--destination", str(tmp_path)],
    )
    assert result.exit_code == 1
    assert "already exists" in result.stdout


def test_force_overwrites(tmp_path: Path) -> None:
    first = runner.invoke(
        app,
        ["--template", "vanilla", "--name", "app", "--destination", str(tmp_path)],
    )
    assert first.exit_code == 0
    second = runner.invoke(
        app,
        [
            "--template", "vanilla",
            "--name", "app",
            "--destination", str(tmp_path),
            "--force",
        ],
    )
    assert second.exit_code == 0, second.output


def test_custom_templates_dir(tmp_path: Path) -> None:
    from tests.conftest import write_template

    write_template(tmp_path / "custom", "custom-tpl")
    (tmp_path / "custom" / "backend" / "custom-tpl" / "f.txt").write_text(
        "hello {{ project_name }}"
    )
    result = runner.invoke(
        app,
        [
            "--templates-dir", str(tmp_path / "custom"),
            "--template", "custom-tpl",
            "--name", "custom-app",
            "--destination", str(tmp_path),
        ],
    )
    assert result.exit_code == 0, result.output
    assert (tmp_path / "custom-app" / "f.txt").read_text() == "hello custom-app"


def test_custom_fullstack_templates_dir(tmp_path: Path) -> None:
    from tests.conftest import write_template

    custom = tmp_path / "custom"
    write_template(custom, "my-api")
    (custom / "backend" / "my-api" / "api.txt").write_text("{{ project_name }}")
    write_template(custom, "my-web", category="frontend")
    (custom / "frontend" / "my-web" / "web.txt").write_text("{{ project_name }}")
    write_template(
        custom, "my-stack", category="fullstack", components=["my-api", "my-web"]
    )

    result = runner.invoke(
        app,
        [
            "--templates-dir", str(custom),
            "--template", "my-stack",
            "--name", "custom-full",
            "--destination", str(tmp_path),
        ],
    )
    assert result.exit_code == 0, result.output
    assert (tmp_path / "custom-full" / "backend" / "api.txt").read_text() == "custom-full"
    assert (tmp_path / "custom-full" / "frontend" / "web.txt").read_text() == "custom-full"


def test_failed_generation_leaves_no_partial_directory(tmp_path: Path) -> None:
    from tests.conftest import write_template

    custom = tmp_path / "custom"
    directory = write_template(custom, "broken-tpl")
    (directory / "main.txt").write_text("{{ unknown_variable }}")

    result = runner.invoke(
        app,
        [
            "--templates-dir", str(custom),
            "--template", "broken-tpl",
            "--name", "broken-app",
            "--destination", str(tmp_path),
        ],
    )
    assert result.exit_code == 1
    assert "unknown_variable" in result.stdout
    assert not (tmp_path / "broken-app").exists()


def test_express_no_tests_keeps_valid_test_script(tmp_path: Path) -> None:
    import json

    result = runner.invoke(
        app,
        [
            "--template", "express-mvc",
            "--name", "api-no-tests",
            "--destination", str(tmp_path),
            "--no-tests",
        ],
    )
    assert result.exit_code == 0, result.output
    package = json.loads((tmp_path / "api-no-tests" / "package.json").read_text())
    assert "tests" not in package["scripts"]["test"]
    assert not (tmp_path / "api-no-tests" / "tests").exists()


def test_package_templates_are_found() -> None:
    templates_dir = get_templates_dir()
    assert (templates_dir / "backend" / "express-mvc" / "template.yaml").is_file()
    assert (templates_dir / "frontend" / "react" / "template.yaml").is_file()