from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
import questionary
from typer.testing import CliRunner

from project_init.cli.app import app

runner = CliRunner()


def _answer(value: object) -> SimpleNamespace:
    return SimpleNamespace(ask=lambda: value)


class TestInteractiveTypeFlag:
    def test_type_filters_categories_without_asking_for_category(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        selects: list[list[object]] = []

        def fake_select(message: str, choices: list[object], **kwargs: object):
            selects.append(list(choices))
            return _answer(choices[0].value)

        texts = iter(["wizard-app", str(tmp_path), ""])
        confirms = iter([False, False, False, False, False, True])

        monkeypatch.setattr(questionary, "select", fake_select)
        monkeypatch.setattr(questionary, "text", lambda *args, **kwargs: _answer(next(texts)))
        monkeypatch.setattr(
            questionary, "confirm", lambda *args, **kwargs: _answer(next(confirms))
        )

        result = runner.invoke(app, ["--type", "frontend"])

        assert result.exit_code == 0, result.output
        assert (tmp_path / "wizard-app").is_dir()
        assert len(selects) == 1  # category prompt skipped
        assert all(choice.value.category == "frontend" for choice in selects[0])
