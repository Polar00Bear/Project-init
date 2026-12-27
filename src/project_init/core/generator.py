"""The generator: orchestrates templates, engine and services to produce a
project directory on disk.

Flow (per spec):

    ProjectConfig → Template → TemplateEngine → Filesystem/CommandRunner → project

The generator is deliberately free of any framework-specific knowledge:
everything it needs lives in the template metadata discovered by the registry.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from project_init.core.registry import Registry
from project_init.core.template_engine import TemplateEngine, TemplateRenderError
from project_init.models.project import ProjectConfig
from project_init.models.stack import Template
from project_init.services.command_runner import CommandRunner, MissingToolError
from project_init.services.filesystem import Filesystem
from project_init.services.git import GitService
from project_init.utils.validation import (
    ValidationError,
    safe_project_path,
    validate_project_name,
)

#: Directories inside a rendered project that are dropped when the user
#: disables the "Tests" option.
_TEST_DIR_NAMES = frozenset({"tests", "test"})

#: Optional fragment directory controlled by the "Docker" option. It is
#: never part of the main render: its contents are applied at the project
#: root by :meth:`Generator._apply_docker`.
DOCKER_FRAGMENT = "docker"

#: Metadata file consumed by the registry; never copied into projects.
METADATA_FILE = "template.yaml"

DEFAULT_README = """# {name}

Project generated with [Project-Init](https://github.com/Polar00Bear/Project-init).

## Development

See the template documentation and the generated source tree for details.
"""

DEFAULT_GITIGNORE = """# Project-Init default ignore rules
__pycache__/
*.py[cod]
node_modules/
dist/
build/
.venv/
venv/
.env
*.log
"""


class GenerationError(Exception):
    """Raised when project generation cannot complete."""


@dataclass
class GenerationResult:
    """Summary of a successful generation."""

    target_dir: Path
    files_created: int
    steps: list[str] = field(default_factory=list)


class Generator:
    """Generate a project directory from a :class:`ProjectConfig`."""

    def __init__(
        self,
        registry: Registry,
        *,
        runner: CommandRunner | None = None,
        filesystem: Filesystem | None = None,
        git: GitService | None = None,
        verbose: bool = False,
    ) -> None:
        self.registry = registry
        self.runner = runner or CommandRunner(verbose=verbose)
        self.filesystem = filesystem or Filesystem()
        self.git = git or GitService(self.runner)
        self.verbose = verbose

    # -- entry point -------------------------------------------------------

    def generate(self, config: ProjectConfig, *, force: bool = False) -> GenerationResult:
        """Generate ``config`` into ``config.destination``.

        Raises:
            ValidationError: invalid project name or destination.
            DestinationExistsError: target exists and ``force`` is false.
            GenerationError: any failure during generation.
        """
        name = validate_project_name(config.name)
        target = safe_project_path(config.destination, name)
        if target.exists() and force:
            # A clean overwrite: the previous project (and any stale files)
            # is removed before regenerating.
            self.filesystem.remove(target)
        self.filesystem.ensure_empty_target(target, force=force)

        steps: list[str] = []
        files = 0

        try:
            if config.template.is_fullstack:
                files += self._generate_fullstack(config, target, steps)
            else:
                files += self._generate_single(config, config.template, target, steps)

            if not config.options.tests:
                self._remove_tests(target)
                steps.append("Tests: skipped")

            if config.options.env_file:
                self._apply_env_file(config, target, steps)

            if config.options.readme:
                self._apply_readme(config, target, steps)

            if config.options.docker:
                self._apply_docker(config, target, steps)

            if config.options.git:
                self._init_git(target, steps)

            if config.options.install_deps:
                self._install_dependencies(config, target, steps)

        except (OSError, ValidationError, TemplateRenderError, GenerationError) as exc:
            # A failed render must not leave a half-written project on disk.
            try:
                self.filesystem.remove(target)
            except OSError:
                pass
            if isinstance(exc, GenerationError):
                raise
            raise GenerationError(str(exc)) from exc

        return GenerationResult(target_dir=target, files_created=files, steps=steps)

    # -- single-template projects -----------------------------------------

    def _generate_single(
        self, config: ProjectConfig, template: Template, target: Path, steps: list[str]
    ) -> int:
        engine = self._engine(config, template)
        files = engine.render_dir(
            self._source_of(template),
            target,
            exclude_dirs=(DOCKER_FRAGMENT, METADATA_FILE),
        )
        steps.append("Directories")
        steps.append(f"Files ({files})")
        return files

    # -- fullstack (component composition) ---------------------------------

    def _generate_fullstack(
        self, config: ProjectConfig, target: Path, steps: list[str]
    ) -> int:
        template = config.template
        if not template.components:
            raise GenerationError(
                f"Fullstack template {template.name!r} declares no components."
            )
        files = 0
        for component_name in template.components:
            component = self.registry.get(component_name)
            subdir_name = component.category  # backend/ or frontend/
            sub_target = target / subdir_name
            files += self._generate_single(config, component, sub_target, steps)
        steps.append("Fullstack assembly")
        return files

    # -- optional features -------------------------------------------------

    def _engine(self, config: ProjectConfig, template: Template) -> TemplateEngine:
        return TemplateEngine(
            variables=config.context(),
            no_render=template.no_render,
        )

    def _remove_tests(self, target: Path) -> None:
        for candidate in target.rglob("*"):
            if candidate.is_dir() and candidate.name in _TEST_DIR_NAMES:
                self.filesystem.remove(candidate)

    def _apply_env_file(self, config: ProjectConfig, target: Path, steps: list[str]) -> None:
        engine = TemplateEngine(config.context())
        applied = False
        for template, destination in self._env_targets(config, target):
            source = self._source_of(template) / template.env_file
            if source.is_file():
                rendered = engine.render_text(source.read_text(encoding="utf-8"))
                self.filesystem.write_text(destination / ".env", rendered)
                applied = True
        steps.append("Environment file (.env)" if applied else "Environment file: none available")

    def _env_targets(
        self, config: ProjectConfig, target: Path
    ) -> list[tuple[Template, Path]]:
        targets: list[tuple[Template, Path]] = [(config.template, target)]
        if config.template.is_fullstack:
            for component_name in config.template.components:
                component = self.registry.get(component_name)
                targets.append((component, target / component.category))
        return targets

    def _apply_readme(self, config: ProjectConfig, target: Path, steps: list[str]) -> None:
        readme = target / "README.md"
        if not readme.exists():
            self.filesystem.write_text(
                readme, DEFAULT_README.format(name=config.name)
            )
        steps.append("README")

    def _apply_docker(self, config: ProjectConfig, target: Path, steps: list[str]) -> None:
        engine = TemplateEngine(config.context())
        applied = False
        for template, destination in self._docker_targets(config, target):
            fragment = self._source_of(template) / DOCKER_FRAGMENT
            if fragment.is_dir():
                engine.render_dir(fragment, destination)
                applied = True
        steps.append("Docker" if applied else "Docker: no fragment")

    def _docker_targets(
        self, config: ProjectConfig, target: Path
    ) -> list[tuple[Template, Path]]:
        targets: list[tuple[Template, Path]] = [(config.template, target)]
        if config.template.is_fullstack:
            for component_name in config.template.components:
                component = self.registry.get(component_name)
                targets.append((component, target / component.category))
        return targets

    def _init_git(self, target: Path, steps: list[str]) -> None:
        self.git.init(target)
        steps.append("Git repository")

    def _install_dependencies(
        self, config: ProjectConfig, target: Path, steps: list[str]
    ) -> None:
        targets = [(config.template, target)]
        if config.template.is_fullstack:
            components = [self.registry.get(name) for name in config.template.components]
            targets = [
                (component, target / component.category) for component in components
            ]
        for template, directory in targets:
            for command in template.install_commands:
                self._require_tools(template)
                self.runner.run(list(command), cwd=directory)
                steps.append(f"Dependencies: {template.name}")

    def _require_tools(self, template: Template) -> None:
        """Ensure every tool required by the template is installed."""
        missing: list[str] = []
        for tool in template.requires:
            try:
                self.runner.require(tool)
            except MissingToolError:
                missing.append(tool)
        if missing:
            raise GenerationError(
                "Missing required tools: " + ", ".join(missing)
                + "\nInstall them before generating this template, "
                "or skip dependency installation."
            )

    def _source_of(self, template: Template) -> Path:
        if template.source_dir is None:
            raise GenerationError(
                f"Template {template.name!r} has no source directory."
            )
        return template.source_dir