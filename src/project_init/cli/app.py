"""Project-Init command line application.

``project-init`` runs an interactive wizard. Every wizard step also exists as
a command line flag, so the tool is scriptable:

    project-init --template express-mvc --name my-api --git --install
"""

# ruff: noqa: B008 - typer.Option() calls in parameter defaults are the
# canonical Typer API pattern.

from __future__ import annotations

import io
import traceback
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from project_init import __version__
from project_init.cli.menu import run_interactive
from project_init.core.generator import GenerationError, Generator
from project_init.core.registry import Registry, RegistryError, TemplateNotFoundError
from project_init.models.options import GenerationOptions
from project_init.models.project import ProjectConfig
from project_init.services.command_runner import CommandRunner
from project_init.services.filesystem import DestinationExistsError
from project_init.utils.paths import get_templates_dir
from project_init.utils.validation import (
    ValidationError,
    validate_destination,
    validate_project_name,
)

console = Console()

BANNER = r"""
╭──────────────────────────────────────────────╮
│                 PROJECT-INIT                 │
│       Project Structure Generator            │
╰──────────────────────────────────────────────╯
"""

CATEGORY_LABELS = {
    "backend": "Backend",
    "frontend": "Frontend",
    "fullstack": "Fullstack",
}


def _print_banner() -> None:
    console.print(BANNER, style="bold cyan")


def _print_error(message: str) -> None:
    console.print(Panel(f"[bold red]✖[/bold red] {message}", border_style="red"))


def _print_success(result) -> None:
    lines = [
        "[bold green]✔[/bold green] Project created successfully!",
        "",
        f"Location: {result.target_dir}",
    ]
    console.print(Panel("\n".join(lines), title="Done", border_style="green"))


def _build_registry(templates_dir: Path | None) -> Registry:
    registry = Registry(get_templates_dir(templates_dir))
    return registry


def _show_list(registry: Registry) -> None:
    table = Table(title="Available templates", border_style="cyan")
    table.add_column("Category", style="magenta", overflow="fold")
    table.add_column("Name", style="bold", overflow="fold")
    table.add_column("Display name", overflow="fold")
    table.add_column("Language", overflow="fold")
    table.add_column("Framework", overflow="fold")
    table.add_column("Architecture", overflow="fold")
    for template in registry.list():
        table.add_row(
            CATEGORY_LABELS.get(template.category, template.category),
            template.name,
            template.display_name,
            template.language,
            template.framework,
            template.architecture or "—",
        )
    # --list must be deterministic and scriptable: render the table with a
    # fixed width so names are never truncated by the terminal size.
    buffer = io.StringIO()
    Console(file=buffer, width=120, force_terminal=True).print(table)
    console.print(buffer.getvalue(), markup=False, end="")
    invalid = registry.invalid()
    if invalid:
        console.print("\n[bold yellow]Ignored directories:[/bold yellow]")
        for name, reason in invalid:
            console.print(f"  [yellow]• {name}:[/yellow] {reason}")


def _build_non_interactive_config(
    registry: Registry,
    template_name: str,
    project_name: str,
    destination: Path,
    author: str,
    options: GenerationOptions,
) -> ProjectConfig:
    try:
        name = validate_project_name(project_name)
        dest = validate_destination(destination)
        template = registry.get(template_name)
    except (ValidationError, TemplateNotFoundError, RegistryError) as exc:
        _print_error(str(exc))
        raise typer.Exit(code=1) from exc

    variables = {"author": author} if author else {}
    return ProjectConfig(
        name=name,
        template=template,
        destination=dest,
        options=options,
        variables=variables,
    )


def _generate(config: ProjectConfig, force: bool, verbose: bool) -> None:
    registry = Registry(get_templates_dir(None))
    runner = CommandRunner(verbose=verbose)
    generator = Generator(registry, runner=runner, verbose=verbose)

    try:
        result = generator.generate(config, force=force)
    except DestinationExistsError as exc:
        _print_error(f"Unable to create project.\n\nReason:\n{exc}")
        raise typer.Exit(code=1) from exc
    except GenerationError as exc:
        _print_error(f"Unable to create project.\n\nReason:\n{exc}")
        raise typer.Exit(code=1) from exc
    except (OSError, ValidationError) as exc:
        _print_error(str(exc))
        raise typer.Exit(code=1) from exc

    for step in result.steps:
        console.print(f"  [bold green]✔[/bold green] {step}")
    _print_success(result)


app = typer.Typer(
    add_completion=False,
    invoke_without_command=True,
    help="Generate project structures from templates.",
)


@app.callback()
def main(
    template: str = typer.Option(
        None, "--template", "-t", help="Template name (non-interactive mode)."
    ),
    project_type: str = typer.Option(
        None, "--type", help="Filter templates by category in interactive mode."
    ),
    name: str = typer.Option(
        None, "--name", "-n", help="Project name (non-interactive mode)."
    ),
    destination: Path = typer.Option(
        None, "--destination", "-d", help="Destination directory (default: current directory)."
    ),
    author: str = typer.Option("", "--author", help="Author name (template variable)."),
    list_templates: bool = typer.Option(
        False, "--list", "-l", help="List available templates and exit."
    ),
    version: bool = typer.Option(
        False, "--version", "-v", help="Show version and exit.", is_eager=True
    ),
    git: bool | None = typer.Option(
        None, "--git/--no-git", help="Initialize a Git repository."
    ),
    env_file: bool | None = typer.Option(
        None, "--env/--no-env", help="Create a .env file."
    ),
    tests: bool | None = typer.Option(
        None, "--tests/--no-tests", help="Include tests."
    ),
    docker: bool | None = typer.Option(
        None, "--docker/--no-docker", help="Add Docker support."
    ),
    install: bool | None = typer.Option(
        None, "--install/--no-install", help="Install dependencies after generation."
    ),
    force: bool = typer.Option(
        False, "--force", help="Overwrite an existing destination directory."
    ),
    templates_dir: Path = typer.Option(
        None,
        "--templates-dir",
        help="Use templates from this directory instead of the bundled ones.",
    ),
    verbose: bool = typer.Option(
        False, "--verbose", help="Print executed commands and extra details."
    ),
    debug: bool = typer.Option(
        False, "--debug", help="Print full tracebacks on errors."
    ),
) -> None:
    """Project-Init: generate backend, frontend and fullstack project structures."""
    if version:
        console.print(f"project-init {__version__}")
        raise typer.Exit()

    _print_banner()
    registry = _build_registry(templates_dir)

    if list_templates:
        _show_list(registry)
        raise typer.Exit()

    options = GenerationOptions()
    if git is not None:
        options.git = git
    if env_file is not None:
        options.env_file = env_file
    if tests is not None:
        options.tests = tests
    if docker is not None:
        options.docker = docker
    if install is not None:
        options.install_deps = install

    try:
        if template is not None:
            if not name:
                _print_error("--name is required with --template.")
                raise typer.Exit(code=1)
            config = _build_non_interactive_config(
                registry, template, name, destination or Path.cwd(), author, options
            )
        else:
            if project_type:
                available = [t.name for t in registry.list(project_type)]
                if not available:
                    _print_error(
                        f"No template found for type {project_type!r}. "
                        "Use --list to see available templates."
                    )
                    raise typer.Exit(code=1)
            config = run_interactive(registry, default_destination=destination)

        _generate(config, force=force, verbose=verbose)
    except KeyboardInterrupt:
        console.print("\n[yellow]Aborted.[/yellow]")
        raise typer.Exit(code=130)
    except RegistryError as exc:
        _print_error(str(exc))
        if debug:
            traceback.print_exc()
        raise typer.Exit(code=1) from exc
    except typer.Exit:
        raise
    except Exception as exc:
        _print_error(str(exc))
        if debug:
            traceback.print_exc()
        raise typer.Exit(code=1) from exc


if __name__ == "__main__":
    app()