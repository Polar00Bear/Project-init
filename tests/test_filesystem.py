"""Tests for the filesystem service."""

from __future__ import annotations

from pathlib import Path

import pytest

from project_init.services.filesystem import (
    DestinationExistsError,
    Filesystem,
)


class TestEnsureEmptyTarget:
    def test_missing_target_is_ok(self, tmp_path: Path) -> None:
        Filesystem().ensure_empty_target(tmp_path / "new")

    def test_existing_target_raises(self, tmp_path: Path) -> None:
        target = tmp_path / "exists"
        target.mkdir()
        with pytest.raises(DestinationExistsError):
            Filesystem().ensure_empty_target(target)

    def test_force_allows_existing(self, tmp_path: Path) -> None:
        target = tmp_path / "exists"
        target.mkdir()
        Filesystem().ensure_empty_target(target, force=True)


class TestCreateAndRemove:
    def test_create_dir_with_parents(self, tmp_path: Path) -> None:
        Filesystem().create_dir(tmp_path / "a" / "b" / "c")
        assert (tmp_path / "a" / "b" / "c").is_dir()

    def test_create_dir_idempotent(self, tmp_path: Path) -> None:
        fs = Filesystem()
        fs.create_dir(tmp_path / "a")
        fs.create_dir(tmp_path / "a")

    def test_remove_tree(self, tmp_path: Path) -> None:
        tree = tmp_path / "tree"
        (tree / "sub").mkdir(parents=True)
        (tree / "sub" / "f.txt").write_text("x")
        Filesystem().remove(tree)
        assert not tree.exists()

    def test_remove_missing_is_silent(self, tmp_path: Path) -> None:
        Filesystem().remove(tmp_path / "missing")


class TestWrite:
    def test_write_text_creates_parents(self, tmp_path: Path) -> None:
        path = tmp_path / "deep" / "file.txt"
        Filesystem().write_text(path, "hello")
        assert path.read_text() == "hello"

    def test_copy_template(self, tmp_path: Path) -> None:
        source = tmp_path / "src"
        source.mkdir()
        (source / "a.txt").write_text("a")
        target = tmp_path / "dst"
        Filesystem().copy_template(source, target)
        assert (target / "a.txt").read_text() == "a"

    def test_ensure_executable(self, tmp_path: Path) -> None:
        path = tmp_path / "run.sh"
        path.write_text("#!/bin/sh")
        path.chmod(0o644)
        Filesystem().ensure_executable(path)
        assert path.stat().st_mode & 0o100