import json
from unittest.mock import Mock

import httpx
import pytest
from azure.core.credentials import AccessToken, TokenCredential

from knowit_portal.scoping import (
    INFERENCE_SCOPE,
    FoundryScoping,
    ScopeRequest,
    ScopeUnavailable,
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
                                        "goal": "Explore solid shapes during lessons.",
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
