"""Tests for the generator: project creation, conflict handling, options."""

from __future__ import annotations

from pathlib import Path

import pytest

from project_init.core.generator import GenerationError, Generator
from project_init.core.registry import Registry
from project_init.models.options import GenerationOptions
from project_init.models.project import ProjectConfig
from project_init.services.command_runner import CommandRunner
from project_init.services.filesystem import DestinationExistsError
from project_init.utils.validation import ValidationError
from tests.conftest import write_template


def dest_dir(tmp_path: Path) -> Path:
    """A destination directory distinct from the templates directory."""
    return tmp_path / "dest"


def make_config(
    templates_dir: Path,
    destination: Path,
    *,
    name: str = "my-api",
    template: str = "demo-api",
    options: GenerationOptions | None = None,
) -> ProjectConfig:
    return ProjectConfig(
        name=name,
        template=Registry(templates_dir).get(template),
        destination=destination,
        options=options or GenerationOptions(),
    )


def generator(templates_dir: Path) -> Generator:
    return Generator(Registry(templates_dir), runner=CommandRunner())


class TestBasicGeneration:
    def test_creates_project(self, templates_dir: Path, tmp_path: Path) -> None:
        config = make_config(templates_dir, dest_dir(tmp_path))
        result = generator(templates_dir).generate(config)

        assert result.target_dir == dest_dir(tmp_path) / "my-api"
        assert result.target_dir.is_dir()
        assert (result.target_dir / "src" / "main.py").is_file()

    def test_renders_variables(self, templates_dir: Path, tmp_path: Path) -> None:
        config = make_config(templates_dir, dest_dir(tmp_path), name="cool-app")
        generator(templates_dir).generate(config)
        content = (dest_dir(tmp_path) / "cool-app" / "src" / "main.py").read_text()
        assert 'NAME = "cool-app"' in content

    def test_metadata_file_not_copied(self, templates_dir: Path, tmp_path: Path) -> None:
        generator(templates_dir).generate(make_config(templates_dir, dest_dir(tmp_path)))
        assert not (dest_dir(tmp_path) / "my-api" / "template.yaml").exists()

    def test_copies_binary_files(self, templates_dir: Path, tmp_path: Path) -> None:
        generator(templates_dir).generate(make_config(templates_dir, dest_dir(tmp_path)))
        assert (dest_dir(tmp_path) / "my-api" / "logo.bin").read_bytes() == b"\x00\x01\x02"

    def test_default_readme_when_missing(self, templates_dir: Path, tmp_path: Path) -> None:
        generator(templates_dir).generate(make_config(templates_dir, dest_dir(tmp_path)))
        assert (dest_dir(tmp_path) / "my-api" / "README.md").exists()

    def test_invalid_name_rejected(self, templates_dir: Path, tmp_path: Path) -> None:
        config = make_config(templates_dir, dest_dir(tmp_path), name="Bad Name")
        with pytest.raises(ValidationError):
            generator(templates_dir).generate(config)

    def test_failed_render_removes_partial_target(
        self, templates_dir: Path, tmp_path: Path
    ) -> None:
        (templates_dir / "backend" / "demo-api" / "bad.txt").write_text(
            "{{ does_not_exist }}"
        )
        config = make_config(templates_dir, dest_dir(tmp_path))
        with pytest.raises(GenerationError, match="does_not_exist"):
            generator(templates_dir).generate(config)
        assert not config.destination.joinpath(config.name).exists()


class TestConflicts:
    def test_refuses_to_overwrite(self, templates_dir: Path, tmp_path: Path) -> None:
        destination = dest_dir(tmp_path)
        generator(templates_dir).generate(make_config(templates_dir, destination))
        with pytest.raises(DestinationExistsError, match="already exists"):
            generator(templates_dir).generate(make_config(templates_dir, destination))

    def test_force_overwrites(self, templates_dir: Path, tmp_path: Path) -> None:
        destination = dest_dir(tmp_path)
        generator(templates_dir).generate(make_config(templates_dir, destination))
        (destination / "my-api" / "extra.txt").write_text("user file")
        generator(templates_dir).generate(
            make_config(templates_dir, destination), force=True
        )
        assert (destination / "my-api" / "src" / "main.py").exists()
        assert not (destination / "my-api" / "extra.txt").exists()


class TestOptions:
    def test_env_file_created(self, templates_dir: Path, tmp_path: Path) -> None:
        options = GenerationOptions(env_file=True)
        generator(templates_dir).generate(
            make_config(templates_dir, dest_dir(tmp_path), options=options)
        )
        env = dest_dir(tmp_path) / "my-api" / ".env"
        assert env.exists()
        assert "NAME=my-api" in env.read_text()

    def test_no_env_file_by_default(self, templates_dir: Path, tmp_path: Path) -> None:
        generator(templates_dir).generate(make_config(templates_dir, dest_dir(tmp_path)))
        assert not (dest_dir(tmp_path) / "my-api" / ".env").exists()

    def test_tests_removed_when_disabled(self, templates_dir: Path, tmp_path: Path) -> None:
        write_template(templates_dir, "with-tests")
        tests = templates_dir / "backend" / "with-tests" / "tests"
        tests.mkdir()
        (tests / "t.py").write_text("x")

        options = GenerationOptions(tests=False)
        config = make_config(templates_dir, dest_dir(tmp_path), template="with-tests", options=options)
        generator(templates_dir).generate(config)
        assert not (dest_dir(tmp_path) / "my-api" / "tests").exists()

    def test_docker_fragment_applied(self, templates_dir: Path, tmp_path: Path) -> None:
        write_template(templates_dir, "with-docker")
        docker = templates_dir / "backend" / "with-docker" / "docker"
        docker.mkdir()
        (docker / "Dockerfile").write_text("FROM node\n")

        options = GenerationOptions(docker=True)
        config = make_config(templates_dir, dest_dir(tmp_path), template="with-docker", options=options)
        generator(templates_dir).generate(config)
        assert (dest_dir(tmp_path) / "my-api" / "Dockerfile").exists()
        assert not (dest_dir(tmp_path) / "my-api" / "docker").exists()

    def test_docker_fragment_absent_by_default(self, templates_dir: Path, tmp_path: Path) -> None:
        write_template(templates_dir, "with-docker")
        docker = templates_dir / "backend" / "with-docker" / "docker"
        docker.mkdir()
        (docker / "Dockerfile").write_text("FROM node\n")

        generator(templates_dir).generate(
            make_config(templates_dir, dest_dir(tmp_path), template="with-docker")
        )
        assert not (dest_dir(tmp_path) / "my-api" / "Dockerfile").exists()

    def test_author_variable(self, templates_dir: Path, tmp_path: Path) -> None:
        config = make_config(templates_dir, dest_dir(tmp_path))
        config.variables["author"] = "Ada Lovelace"
        generator(templates_dir).generate(config)
        assert config.context()["author"] == "Ada Lovelace"


class TestFullstack:
    def test_generates_components_in_subdirs(self, tmp_path: Path) -> None:
        write_template(tmp_path, "api")
        (tmp_path / "backend" / "api" / "src").mkdir()
        (tmp_path / "backend" / "api" / "src" / "main.py").write_text(
            'NAME = "{{ project_name }}"'
        )
        write_template(tmp_path, "web", category="frontend")
        write_template(
            tmp_path,
            "stack",
            category="fullstack",
            components=["api", "web"],
        )
        config = ProjectConfig(
            name="full-app",
            template=Registry(tmp_path).get("stack"),
            destination=dest_dir(tmp_path),
            options=GenerationOptions(),
        )
        result = generator(tmp_path).generate(config)

        assert (result.target_dir / "backend" / "src" / "main.py").is_file()
        assert (result.target_dir / "frontend").is_dir()
        assert not (result.target_dir / "backend" / "template.yaml").exists()

    def test_env_file_applies_to_fullstack_components(self, tmp_path: Path) -> None:
        api = write_template(tmp_path, "api", env_file=".env.example")
        (api / ".env.example").write_text("API={{ project_name }}\n")
        web = write_template(tmp_path, "web", category="frontend", env_file=".env.example")
        (web / ".env.example").write_text("WEB={{ project_name }}\n")
        stack = write_template(
            tmp_path,
            "stack",
            category="fullstack",
            components=["api", "web"],
            env_file=".env.example",
        )
        (stack / ".env.example").write_text("ROOT={{ project_name }}\n")

        config = ProjectConfig(
            name="full-app",
            template=Registry(tmp_path).get("stack"),
            destination=dest_dir(tmp_path),
            options=GenerationOptions(env_file=True),
        )
        result = generator(tmp_path).generate(config)

        assert "ROOT=full-app" in (result.target_dir / ".env").read_text()
        assert "API=full-app" in (result.target_dir / "backend" / ".env").read_text()
        assert "WEB=full-app" in (result.target_dir / "frontend" / ".env").read_text()

    def test_fullstack_without_components_rejected(self, tmp_path: Path) -> None:
        write_template(tmp_path, "stack", category="fullstack")
        config = ProjectConfig(
            name="full-app",
            template=Registry(tmp_path).get("stack"),
            destination=dest_dir(tmp_path),
            options=GenerationOptions(),
        )
        with pytest.raises(GenerationError, match="no components"):
            generator(tmp_path).generate(config)


class TestGit:
    def test_git_initialized_when_requested(self, templates_dir: Path, tmp_path: Path) -> None:
        if not _git_available():
            pytest.skip("git not installed")
        options = GenerationOptions(git=True)
        result = generator(templates_dir).generate(
            make_config(templates_dir, dest_dir(tmp_path), options=options)
        )
        assert (result.target_dir / ".git").is_dir()

    def test_no_git_by_default(self, templates_dir: Path, tmp_path: Path) -> None:
        generator(templates_dir).generate(make_config(templates_dir, dest_dir(tmp_path)))
        assert not (dest_dir(tmp_path) / "my-api" / ".git").exists()


def _git_available() -> bool:
    from project_init.services.command_runner import CommandRunner, MissingToolError

    try:
        CommandRunner().require("git")
        return True
    except (MissingToolError, OSError):
        return False