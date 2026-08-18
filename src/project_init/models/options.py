"""Optional features the user can toggle at generation time."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class GenerationOptions:
    """User choices applied on top of a template.

    Attributes:
        git: Initialize a git repository in the generated project.
        env_file: Create an environment file (``.env``) from the template's
            ``.env.example`` when available.
        readme: Write a project README when the template ships none.
        tests: Keep/install the test scaffold shipped with the template.
        docker: Add a Dockerfile and ``docker-compose.yml`` at the project root.
        install_deps: Run the template's dependency installer (``npm install``,
            ``pip install``, ``mvn compile``...) after generation.
    """

    git: bool = False
    env_file: bool = False
    readme: bool = True
    tests: bool = True
    docker: bool = False
    install_deps: bool = False

    def as_dict(self) -> dict[str, bool]:
        """Return the options as a plain mapping (used for summaries)."""
        return {
            "git": self.git,
            "env_file": self.env_file,
            "readme": self.readme,
            "tests": self.tests,
            "docker": self.docker,
            "install_deps": self.install_deps,
        }

    def merge(self, **overrides: bool) -> None:
        """Apply only the explicitly provided overrides in place."""
        for key, value in overrides.items():
            if hasattr(self, key):
                setattr(self, key, bool(value))