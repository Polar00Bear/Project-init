"""Aggregate configuration of a project to generate."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from project_init.models.options import GenerationOptions
from project_init.models.stack import Template


@dataclass
class ProjectConfig:
    """Everything needed to generate a project.

    Attributes:
        name: Project name (validated against :func:`project_init.utils.validation`).
        template: The template metadata used for generation.
        destination: Parent directory in which the project folder is created.
        options: Optional features to apply after scaffolding.
        variables: Extra variables exposed to the template engine.
    """

    name: str
    template: Template
    destination: Path
    options: GenerationOptions
    variables: dict[str, str] = field(default_factory=dict)

    @property
    def target_dir(self) -> Path:
        """Absolute path of the generated project directory."""
        return self.destination / self.name

    def context(self) -> dict[str, str]:
        """Variables available to the template engine."""
        package_name = self.name.replace("-", "_").replace(".", "_")
        context = {
            "project_name": self.name,
            "package_name": package_name,
            "package_dir": package_name.replace(".", "/"),
            "description": f"{self.name} project generated with Project-Init",
            "author": "",
        }
        context.update(self.variables)
        return context