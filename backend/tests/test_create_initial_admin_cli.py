from __future__ import annotations

import pytest

from app.scripts import create_initial_admin as cli


class _TerminalInput:
    def __init__(self, *, interactive: bool) -> None:
        self.interactive = interactive

    def isatty(self) -> bool:
        return self.interactive


def test_interactive_password_retries_until_confirmation_and_policy_pass(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("INITIAL_ADMIN_PASSWORD", raising=False)
    monkeypatch.setattr(cli.sys, "stdin", _TerminalInput(interactive=True))
    answers = iter(
        [
            "too-short",
            "too-short",
            "StrongAdmin!2026",
            "DifferentAdmin!2026",
            "StrongAdmin!2026",
            "StrongAdmin!2026",
        ]
    )
    monkeypatch.setattr(cli, "getpass", lambda _: next(answers))

    assert cli._password() == "StrongAdmin!2026"
    output = capsys.readouterr().out
    assert "Mật khẩu chưa đạt yêu cầu" in output
    assert "Xác nhận mật khẩu không khớp" in output


def test_environment_password_is_validated(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("INITIAL_ADMIN_PASSWORD", "too-short")

    with pytest.raises(RuntimeError, match="chưa đạt yêu cầu"):
        cli._password()


def test_noninteractive_run_requires_environment_password(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("INITIAL_ADMIN_PASSWORD", raising=False)
    monkeypatch.setattr(cli.sys, "stdin", _TerminalInput(interactive=False))

    with pytest.raises(RuntimeError, match="Thiếu biến môi trường"):
        cli._password()
