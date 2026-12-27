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