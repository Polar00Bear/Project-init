"""Data models describing project templates (stacks)."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

VALID_CATEGORIES = ("backend", "frontend", "fullstack")


@dataclass(frozen=True)
class Template:
    """Metadata of a discoverable project template.

    Attributes:
        name: Unique machine-readable identifier, e.g. ``express-mvc``.
        display_name: Human friendly name shown in menus, e.g. ``Express MVC``.
        category: One of ``backend``, ``frontend`` or ``fullstack``.
        language: Primary language, e.g. ``javascript``, ``python``.
        framework: Framework name, e.g. ``express``, ``fastapi``.
        architecture: Architectural style, e.g. ``mvc``, ``layered``.
        description: Short description used in listings.
        requires: External tools required at generation time, e.g. ``npm``.
        components: For fullstack templates, names of the sub-templates to
            assemble (e.g. ``["express-mvc", "react"]``).
        no_render: File patterns that must be copied verbatim (never templated).
        env_file: Name of the file used to produce the ``.env`` when the user
            asks for an environment file (e.g. ``.env.example``).
        install_commands: Commands run when the user asks to install
            dependencies, e.g. ``(("npm", "install"),)``.
        source_dir: Directory this template was loaded from (discovery path).
    """

    name: str
    display_name: str
    category: str
    language: str
    framework: str
    architecture: str = ""
    description: str = ""
    requires: tuple[str, ...] = ()
    components: tuple[str, ...] = ()
    no_render: tuple[str, ...] = ()
    env_file: str = ""
    install_commands: tuple[tuple[str, ...], ...] = ()
    source_dir: Path | None = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self.category not in VALID_CATEGORIES:
            raise ValueError(
                f"Template {self.name!r}: invalid category {self.category!r}, "
                f"expected one of {VALID_CATEGORIES}"
            )
        if not self.name or not self.display_name:
            raise ValueError(
                f"Template {self.name!r}: 'name' and 'display_name' are required"
            )

    @property
    def is_fullstack(self) -> bool:
        """True when the template is a composition of sub-templates."""
        return self.category == "fullstack"

    @property
    def needs_component_lookup(self) -> bool:
        """True when the generator must resolve ``components`` against the registry."""
        return bool(self.components)