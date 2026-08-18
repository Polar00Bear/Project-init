"""Tests for project name and destination validation."""

from __future__ import annotations

import pytest

from project_init.utils.validation import (
    ValidationError,
    safe_project_path,
    validate_destination,
    validate_project_name,
)


class TestProjectName:
    @pytest.mark.parametrize(
        "name",
        [
            "my-api",
            "my_api",
            "myapi",
            "a1",
            "backend-service-v2",
            "x" * 64,
        ],
    )
    def test_valid_names(self, name: str) -> None:
        assert validate_project_name(name) == name

    @pytest.mark.parametrize(
        "name",
        [
            "",
            "A",
            "MyApi",
            "my api",
            "my.api",
            "1abc",
            "-abc",
            "_abc",
            "my/api",
            "my..api",
            "..",
            ".",
            ".git",
            "con",
            "x" * 65,
        ],
    )
    def test_invalid_names(self, name: str) -> None:
        with pytest.raises(ValidationError):
            validate_project_name(name)


class TestDestination:
    def test_valid_destination(self, tmp_path) -> None:
        result = validate_destination(tmp_path)
        assert result == tmp_path.resolve()

    def test_missing_destination(self, tmp_path) -> None:
        missing = tmp_path / "nope"
        with pytest.raises(ValidationError, match="does not exist"):
            validate_destination(missing)

    def test_file_is_not_directory(self, tmp_path) -> None:
        a_file = tmp_path / "file.txt"
        a_file.write_text("x")
        with pytest.raises(ValidationError, match="not a directory"):
            validate_destination(a_file)

    def test_home_expansion(self, tmp_path, monkeypatch) -> None:
        monkeypatch.setenv("HOME", str(tmp_path))
        (tmp_path / "sub").mkdir()
        assert validate_destination("~/sub") == (tmp_path / "sub").resolve()


class TestSafeProjectPath:
    def test_guards_against_escape(self, tmp_path) -> None:
        with pytest.raises(ValidationError):
            safe_project_path(tmp_path, "../escape")

    def test_builds_child_path(self, tmp_path) -> None:
        assert safe_project_path(tmp_path, "my-api") == (tmp_path / "my-api").resolve()