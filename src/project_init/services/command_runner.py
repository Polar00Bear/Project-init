"""Command runner: the only place where external commands are executed.

Responsibilities:
* resolve binaries with ``shutil.which`` before running anything;
* execute commands as argument lists (never a shell string);
* capture stdout/stderr and the exit code;
* optionally show what is being run (verbose mode) and display failures.

Never use ``shell=True``: it enables command injection. User-supplied values
(such as the project name) must never end up in a command string.
"""

from __future__ import annotations

import shutil
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path


class CommandError(Exception):
    """Raised when a command exits with a non-zero status."""


class MissingToolError(CommandError):
    """Raised when a required system tool is not installed."""


@dataclass
class CommandResult:
    """Outcome of a successfully executed command."""

    command: list[str]
    exit_code: int
    stdout: str
    stderr: str
    duration_ms: int = 0

    @property
    def ok(self) -> bool:
        return self.exit_code == 0


@dataclass
class CommandRunner:
    """Run commands safely, capturing output."""

    verbose: bool = False
    env: dict[str, str] = field(default_factory=dict)

    def require(self, tool: str, *, hint: str = "") -> str:
        """Resolve a tool name to its path or raise :class:`MissingToolError`.

        ``hint`` is an optional human friendly message explaining how to
        install the tool.
        """
        resolved = shutil.which(tool)
        if resolved is None:
            message = f"{tool} was not found."
            if hint:
                message += f"\n\n{hint}"
            raise MissingToolError(message)
        return resolved

    def run(
        self,
        command: Sequence[str],
        *,
        cwd: Path | None = None,
        check: bool = True,
        timeout: int | None = None,
    ) -> CommandResult:
        """Run ``command`` (an argument list) and return its result.

        Raises :class:`CommandError` when ``check`` is true and the exit code
        is non-zero.
        """
        argv = [str(part) for part in command]
        if not argv:
            raise ValueError("Cannot run an empty command.")
        if self.verbose:
            print(f"$ {' '.join(argv)}")

        environment = None
        if self.env:
            import os

            environment = {**os.environ, **self.env}

        try:
            proc = subprocess.run(
                argv,
                cwd=str(cwd) if cwd else None,
                env=environment,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,  # exit code is handled by the caller
            )
        except FileNotFoundError as exc:
            raise MissingToolError(
                f"Command {argv[0]!r} could not be executed (not found)."
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise CommandError(
                f"Command timed out after {timeout}s: {' '.join(argv)}"
            ) from exc

        result = CommandResult(
            command=argv,
            exit_code=proc.returncode,
            stdout=proc.stdout or "",
            stderr=proc.stderr or "",
        )
        if check and not result.ok:
            details = result.stderr.strip() or result.stdout.strip() or "(no output)"
            raise CommandError(
                f"Command failed ({result.exit_code}): {' '.join(argv)}\n\n{details}"
            )
        return result

    def run_async(self, command: Sequence[str], *, cwd: Path | None = None) -> None:
        """Run a command in the background (no capture, no check).

        Used for long-lived processes (dev servers). It is the caller's
        responsibility to kill the process.
        """
        if self.verbose:
            print(f"$ {' '.join(str(c) for c in command)}")
        subprocess.Popen(
            [str(c) for c in command],
            cwd=str(cwd) if cwd else None,
            start_new_session=True,
        )