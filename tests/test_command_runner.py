"""Tests for the command runner (safe command execution)."""

from __future__ import annotations

import pytest

from project_init.services.command_runner import (
    CommandError,
    CommandRunner,
    MissingToolError,
)


class TestRun:
    def test_successful_command(self) -> None:
        result = CommandRunner().run(["python3", "-c", "print('hello')"])
        assert result.ok
        assert result.exit_code == 0
        assert "hello" in result.stdout

    def test_captures_stdout_and_stderr(self) -> None:
        result = CommandRunner().run(
            ["python3", "-c", "import sys; print('out'); print('err', file=sys.stderr)"]
        )
        assert "out" in result.stdout
        assert "err" in result.stderr

    def test_non_zero_exit_raises(self) -> None:
        with pytest.raises(CommandError, match="Command failed"):
            CommandRunner().run(["python3", "-c", "import sys; sys.exit(3)"])

    def test_check_false_returns_result(self) -> None:
        result = CommandRunner().run(
            ["python3", "-c", "import sys; sys.exit(3)"], check=False
        )
        assert result.exit_code == 3
        assert not result.ok

    def test_missing_binary_raises(self) -> None:
        with pytest.raises(MissingToolError):
            CommandRunner().run(["definitely-not-a-real-tool-xyz"])

    def test_cwd_support(self, tmp_path) -> None:
        result = CommandRunner().run(["pwd"], cwd=tmp_path)
        assert str(tmp_path) in result.stdout

    def test_empty_command_rejected(self) -> None:
        with pytest.raises(ValueError):
            CommandRunner().run([])

    def test_timeout(self) -> None:
        with pytest.raises(CommandError, match="timed out"):
            CommandRunner().run(["sleep", "5"], timeout=1)


class TestRequire:
    def test_existing_tool(self) -> None:
        path = CommandRunner().require("python3")
        assert path

    def test_missing_tool_raises_with_hint(self) -> None:
        with pytest.raises(MissingToolError, match="Install X"):
            CommandRunner().require("definitely-not-a-real-tool-xyz", hint="Install X")

    def test_require_message(self) -> None:
        with pytest.raises(MissingToolError, match="not found"):
            CommandRunner().require("definitely-not-a-real-tool-xyz")