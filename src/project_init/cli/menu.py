"""Interactive menu flow: category → template → options → confirmation."""

from __future__ import annotations

from pathlib import Path

import questionary
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from project_init.cli.prompts import (
    ask_author,
    ask_destination,
    ask_project_name,
    ask_yes_no,
    select_template,
)
from project_init.core.registry import Registry
from project_init.models.options import GenerationOptions
from project_init.models.project import ProjectConfig
from project_init.utils.validation import validate_destination, validate_project_name

CATEGORY_LABELS = {
    "backend": "Backend",
    "frontend": "Frontend",
    "fullstack": "Fullstack",
}

console = Console()


def run_interactive(
    registry: Registry,
    default_destination: Path | None = None,
    default_category: str | None = None,
) -> ProjectConfig:
    """Run the interactive wizard and return the resulting configuration.

    Raises :class:`KeyboardInterrupt` when the user aborts.
    """
    category = default_category or _select_category(registry)
    templates = registry.list(category)
    template = select_template(templates)

    name = ask_project_name()
    destination = ask_destination(default_destination)
    author = ask_author()

    options = _ask_options()
    variables = {"author": author} if author else {}

    config = ProjectConfig(
        name=name,
        template=template,
        destination=destination,
        options=options,
        variables=variables,
    )
    validate_project_name(config.name)
    validate_destination(config.destination)

    if _confirm_summary(config):
        return config
    raise KeyboardInterrupt


def _select_category(registry: Registry) -> str:
    categories = registry.categories()
    choices = [
        questionary.Choice(title=CATEGORY_LABELS.get(c, c.title()), value=c)
        for c in categories
    ]
    selected = questionary.select(
        "What do you want to create?", choices=choices
    ).ask()
    if selected is None:
        raise KeyboardInterrupt
    return selected


def _ask_options() -> GenerationOptions:
    options = GenerationOptions()
    options.git = ask_yes_no("Initialize Git repository?", default=True)
    options.env_file = ask_yes_no("Create an environment file (.env)?", default=True)
    options.tests = ask_yes_no("Include tests?", default=True)
    options.docker = ask_yes_no("Add Docker support?", default=False)
    options.install_deps = ask_yes_no("Install dependencies?", default=False)
    return options


def _confirm_summary(config: ProjectConfig) -> bool:
    table = Table(show_header=False, box=None, padding=(0, 2))
    rows = [
        ("Name", config.name),
        ("Type", CATEGORY_LABELS.get(config.template.category, config.template.category)),
        ("Technology", config.template.language),
        ("Framework", config.template.framework),
        ("Architecture", config.template.architecture or "—"),
        ("Git", _yes_no(config.options.git)),
        ("Tests", _yes_no(config.options.tests)),
        ("Docker", _yes_no(config.options.docker)),
        ("Dependencies", _yes_no(config.options.install_deps)),
    ]
    for label, value in rows:
        table.add_row(f"[bold]{label}:[/bold]", str(value))
    console.print(
        Panel(table, title="Project summary", border_style="cyan", expand=False)
    )
    answer = questionary.confirm("Create project?", default=True).ask()
    return bool(answer)


def _yes_no(value: bool) -> str:
    return "Yes" if value else "No"