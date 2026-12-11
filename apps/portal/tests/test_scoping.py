import json
from unittest.mock import Mock

import httpx
import pytest
from azure.core.credentials import AccessToken, TokenCredential

from knowit_portal.scoping import (
    AGENT_SCOPE,
    INFERENCE_SCOPE,
    FoundryPromptAgent,
    FoundryScoping,
    ScopeRequest,
    ScopeUnavailable,
    prompt_agent_definition,
)


def test_foundry_uses_the_conversation_to_return_a_brief() -> None:
    def model(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/openai/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer test-token"
        body = json.loads(request.content)
        assert body["store"] is False
        assert body["messages"][-2:] == [
            {"role": "assistant", "content": "Who will use the app?"},
            {"role": "user", "content": "Year seven students in maths lessons."},
        ]
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "content": json.dumps(
                                {
                                    "reply": "Please review the classroom scope.",
                                    "brief": {
                                        "title": "Geometry classroom",
                                        "goal": (
                                            "Explore solid shapes during lessons."
                                        ),
                                        "acceptance_criteria": [
                                            "Rotate a cube.",
                                            "Reset its orientation.",
                                        ],
                                    },
                                }
                            )
                        },
                    }
                ],
            },
        )

    credential = Mock(spec=TokenCredential)
    credential.get_token.return_value = AccessToken("test-token", 60)
    service = FoundryScoping(
        "https://example.openai.azure.com",
        "scope-model",
        credential,
        transport=httpx.MockTransport(model),
    )
    result = service.clarify(
        ScopeRequest.model_validate(
            {
                "messages": [
                    {"role": "user", "content": "I'd like a cube app."},
                    {"role": "assistant", "content": "Who will use the app?"},
                    {
                        "role": "user",
                        "content": "Year seven students in maths lessons.",
                    },
                ]
            }
        )
    )
    credential.get_token.assert_called_once_with(INFERENCE_SCOPE)
    assert result.brief is not None
    assert result.brief.title == "Geometry classroom"


@pytest.mark.parametrize("status", [200, 429])
def test_no_reply_is_synthesized_when_provider_fails(status: int) -> None:
    credential = Mock(spec=TokenCredential)
    credential.get_token.return_value = AccessToken("test-token", 60)
    service = FoundryScoping(
        "https://example.openai.azure.com",
        "scope-model",
        credential,
        transport=httpx.MockTransport(
            lambda _: httpx.Response(status, json={"choices": []})
        ),
    )
    with pytest.raises(ScopeUnavailable):
        service.clarify(
            ScopeRequest.model_validate(
                {
                    "messages": [
                        {"role": "user", "content": "I'd like a cube app."},
                    ]
                }
            )
        )


def test_prompt_agent_uses_the_project_agent_protocol() -> None:
    def agent(request: httpx.Request) -> httpx.Response:
        assert request.url.path == (
            "/api/projects/test-project/agents/intake"
            "/endpoint/protocols/openai/responses"
        )
        assert request.url.params["api-version"] == "v1"
        assert request.headers["Authorization"] == "Bearer agent-token"
        body = json.loads(request.content)
        assert body["store"] is False
        assert body["input"] == [
            {"role": "user", "content": "I'd like a cube app."},
            {"role": "assistant", "content": "Who will use the app?"},
            {"role": "user", "content": "Year seven students."},
        ]
        return httpx.Response(
            200,
            json={
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "role": "assistant",
                        "content": [
                            {
                                "type": "output_text",
                                "text": json.dumps(
                                    {
                                        "reply": "Please review the classroom scope.",
                                        "brief": {
                                            "title": "Geometry classroom",
                                            "goal": (
                                                "Explore solid shapes during lessons."
                                            ),
                                            "acceptance_criteria": [
                                                "Rotate a cube.",
                                                "Reset its orientation.",
                                            ],
                                        },
                                    }
                                ),
                            }
                        ],
                    }
                ],
            },
        )

    credential = Mock(spec=TokenCredential)
    credential.get_token.return_value = AccessToken("agent-token", 60)
    service = FoundryPromptAgent(
        "https://example.services.ai.azure.com/api/projects/test-project",
        "intake",
        credential,
        transport=httpx.MockTransport(agent),
    )
    result = service.clarify(
        ScopeRequest.model_validate(
            {
                "messages": [
                    {"role": "user", "content": "I'd like a cube app."},
                    {"role": "assistant", "content": "Who will use the app?"},
                    {"role": "user", "content": "Year seven students."},
                ]
            }
        )
    )
    credential.get_token.assert_called_once_with(AGENT_SCOPE)
    assert result.brief is not None
    assert result.brief.title == "Geometry classroom"


def test_prompt_agent_rejects_incomplete_or_unstructured_responses() -> None:
    credential = Mock(spec=TokenCredential)
    credential.get_token.return_value = AccessToken("agent-token", 60)
    service = FoundryPromptAgent(
        "https://example.services.ai.azure.com/api/projects/test-project",
        "intake",
        credential,
        transport=httpx.MockTransport(
            lambda _: httpx.Response(
                200,
                json={
                    "status": "in_progress",
                    "output": [],
                },
            )
        ),
    )
    with pytest.raises(ScopeUnavailable):
        service.clarify(
            ScopeRequest.model_validate(
                {"messages": [{"role": "user", "content": "I'd like a cube app."}]}
            )
        )


def test_prompt_agent_definition_uses_strict_structured_output_without_tools() -> None:
    definition = prompt_agent_definition("test-deployment")

    assert definition["kind"] == "prompt"
    assert definition["model"] == "test-deployment"
    assert "tools" not in definition
    text = definition.get("text")
    assert isinstance(text, dict)
    format_config = text.get("format")
    assert isinstance(format_config, dict)
    assert format_config.get("type") == "json_schema"
    assert format_config.get("strict") is True
    schema = format_config.get("schema")
    assert isinstance(schema, dict)
    assert schema.get("required") == ["reply", "brief"]
