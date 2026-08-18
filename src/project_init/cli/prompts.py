"""Interactive question helpers (questionary based).

These functions are pure "ask" helpers: they never validate or decide, they
simply translate user input into model values. Validation happens upstream.
"""

from __future__ import annotations

from pathlib import Path

import questionary

from project_init.models.stack import Template
from project_init.utils.validation import PROJECT_NAME_RE, ValidationError


def select_template(templates: list[Template], message: str = "What do you want to create?") -> Template:
    """Let the user pick a template among ``templates`` (arrow keys)."""
    choices = [
        questionary.Choice(
            title=f"{t.display_name}  ({t.language} / {t.framework})",
            value=t,
        )
        for t in templates
    ]
    selected = questionary.select(message, choices=choices).ask()
    if selected is None:
        raise KeyboardInterrupt
    return selected


def ask_project_name(default: str = "") -> str:
    """Ask for a project name, re-prompting while the input is invalid."""
    while True:
        raw = questionary.text(
            "Project name:",
            default=default,
            instruction="lowercase letters, digits, '-' and '_'",
        ).ask()
        if raw is None:
            raise KeyboardInterrupt
        raw = raw.strip()
        try:
            if not PROJECT_NAME_RE.fullmatch(raw):
                raise ValidationError(
                    "Use only lowercase letters, digits, dashes and underscores, "
                    "starting with a letter."
                )
            return raw
        except ValidationError as exc:
            questionary.print(f"  ✖ {exc}", style="bold red")


def ask_destination(default: Path | None = None) -> Path:
    """Ask for the destination directory (expanded to an absolute path)."""
    default_str = str(default.expanduser()) if default else str(Path.cwd())
    while True:
        raw = questionary.text(
            "Destination directory:", default=default_str
        ).ask()
        if raw is None:
            raise KeyboardInterrupt
        path = Path(raw).expanduser()
        if path.exists() and path.is_dir():
            return path.resolve()
        questionary.print(f"  ✖ Directory does not exist: {path}", style="bold red")


def ask_yes_no(message: str, default: bool = True) -> bool:
    """Ask a Yes/No question."""
    answer = questionary.confirm(message, default=default).ask()
    if answer is None:
        raise KeyboardInterrupt
    return bool(answer)


def ask_author() -> str:
    """Ask an optional author name (may be left empty)."""
    raw = questionary.text(
        "Author (optional):", default="", instruction="leave empty to skip"
    ).ask()
    if raw is None:
        raise KeyboardInterrupt
    return raw.strip()