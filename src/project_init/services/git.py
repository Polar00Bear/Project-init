"""Git integration: initialize repositories safely."""

from __future__ import annotations

from pathlib import Path

from project_init.services.command_runner import CommandRunner, MissingToolError


class GitService:
    """Small wrapper around ``git init`` for generated projects."""

    def __init__(self, runner: CommandRunner) -> None:
        self.runner = runner

    def available(self) -> bool:
        """True when ``git`` is installed on the system."""
        try:
            self.runner.require("git")
            return True
        except MissingToolError:
            return False

    def init(self, project_dir: Path) -> None:
        """Initialize a git repository in ``project_dir``.

        Raises :class:`~project_init.services.command_runner.MissingToolError`
        when git is not installed, :class:`CommandError` when ``git init``
        fails.
        """
        self.runner.require(
            "git", hint="Install Git (e.g. 'sudo apt install git') or skip the Git option."
        )
        self.runner.run(["git", "init"], cwd=project_dir)
        self.runner.run(["git", "add", "-A"], cwd=project_dir, check=False)
        if self.runner.verbose:
            print(f"git: repository initialized in {project_dir}")