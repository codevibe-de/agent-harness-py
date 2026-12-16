import sys
from pathlib import Path
from unittest.mock import patch

import anthropic
import httpx2
import pytest
from anthropic.lib.credentials import WorkloadIdentityError

from harness.cli import main


@pytest.mark.parametrize(("error", "reason"), [
    (WorkloadIdentityError(
        "credentials file for profile 'default' (authentication.type 'user_oauth' with client_id) "
        "must include 'refresh_token': /example/credentials/default.json"
    ), "missing a refresh token"),
    (TypeError("Could not resolve authentication method."), "No Anthropic credentials found"),
    (anthropic.AuthenticationError(
        "Unauthorized",
        response=httpx2.Response(401, request=httpx2.Request("POST", "https://example.org")),
        body=None,
    ), "Anthropic rejected your credentials"),
])
def test_auth_error_explains_recovery(
    error: Exception, reason: str, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["harness", "hello"])
    with patch("harness.cli.anthropic.Anthropic") as client:
        client.return_value.messages.create.side_effect = error
        with pytest.raises(SystemExit) as exit_info:
            main()

    output = capsys.readouterr()
    assert exit_info.value.code == 1
    assert reason not in output.out
    assert reason in output.err
    assert "ant auth login" in output.err


def test_interactive_auth_error_returns_to_prompt(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["harness"])
    with patch("builtins.input", side_effect=["hello", "quit"]) as read_prompt:
        with patch("harness.cli.anthropic.Anthropic") as client:
            client.return_value.messages.create.side_effect = WorkloadIdentityError("must include 'refresh_token'")
            main()

    assert read_prompt.call_count == 2
    assert "missing a refresh token" in capsys.readouterr().err
