import json
from unittest.mock import MagicMock

import httpx
import pytest

from vibeforge_api.intake_agent import FoundryIntakeAgent, IntakeAgentError


@pytest.fixture
def foundry(monkeypatch: pytest.MonkeyPatch) -> tuple[FoundryIntakeAgent, MagicMock, MagicMock]:
    credential = MagicMock()
    credential.get_token.return_value.token = "synthetic-token"
    monkeypatch.setattr("vibeforge_api.intake_agent.AzureCliCredential", lambda **_: credential)
    post = MagicMock()
    monkeypatch.setattr("vibeforge_api.intake_agent.httpx.post", post)
    agent = FoundryIntakeAgent("https://example.test/project", "intake", "1", "azure-cli", "tenant")
    return agent, credential, post


def response(reply: object, version: str = "1", status: str = "completed") -> MagicMock:
    result = MagicMock()
    result.json.return_value = {
        "status": status,
        "agent_reference": {"name": "intake", "version": version},
        "output": [{
            "type": "message",
            "role": "assistant",
            "content": [{"type": "output_text", "text": json.dumps(reply)}],
        }],
    }
    return result


def test_first_reply_pins_version_and_disables_foundry_response_storage(
    foundry: tuple[FoundryIntakeAgent, MagicMock, MagicMock],
) -> None:
    agent, credential, post = foundry
    post.return_value = response({"reply": "Who will use it?", "brief": None})
    reply = agent.first_reply("Synthetic idea")
    assert reply.role == "assistant"
    assert reply.content == "Who will use it?"
    kwargs = post.call_args.kwargs
    assert kwargs["json"]["store"] is False
    assert kwargs["json"]["agent_reference"] == {
        "type": "agent_reference", "name": "intake", "version": "1"
    }
    assert kwargs["json"]["input"] == [{"role": "user", "content": "Synthetic idea"}]
    credential.close.assert_called_once()


@pytest.mark.parametrize(
    "result",
    [
        response({"reply": "Question?", "brief": None}, version="2"),
        response({"reply": "Question?", "brief": None}, status="incomplete"),
        response({"reply": " ", "brief": None}),
        response({"reply": "Question?", "brief": {}}),
        response({"reply": "Question?", "brief": None, "extra": True}),
    ],
)
def test_unexpected_or_invalid_agent_output_fails(
    foundry: tuple[FoundryIntakeAgent, MagicMock, MagicMock], result: MagicMock
) -> None:
    agent, credential, post = foundry
    post.return_value = result
    with pytest.raises(IntakeAgentError):
        agent.first_reply("Synthetic idea")
    credential.close.assert_called_once()


def test_network_failure_is_explicit(
    foundry: tuple[FoundryIntakeAgent, MagicMock, MagicMock],
) -> None:
    agent, credential, post = foundry
    post.side_effect = httpx.ConnectError("unavailable")
    with pytest.raises(IntakeAgentError):
        agent.first_reply("Synthetic idea")
    credential.close.assert_called_once()


def test_intake_is_disabled_without_explicit_opt_in(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("VIBEFORGE_FOUNDRY_INTAKE_ENABLED", raising=False)
    with pytest.raises(IntakeAgentError, match="disabled"):
        FoundryIntakeAgent.from_env("tenant")
