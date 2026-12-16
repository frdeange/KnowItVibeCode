import logging
import os
from typing import Literal, Protocol
from urllib.parse import urlparse

import httpx
from azure.core.exceptions import AzureError
from azure.identity import AzureCliCredential, ManagedIdentityCredential
from pydantic import BaseModel, ConfigDict, ValidationError

from vibeforge_api.conversations import Message

logger = logging.getLogger(__name__)


class IntakeAgentError(Exception):
    pass


class IntakeAgent(Protocol):
    def first_reply(self, idea: str) -> Message: ...


class FirstReply(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reply: str
    brief: None


class FoundryIntakeAgent:
    def __init__(
        self, endpoint: str, agent_name: str, agent_version: str,
        auth_mode: Literal["azure-cli", "managed-identity"],
        tenant_id: str, managed_identity_client_id: str | None = None,
    ) -> None:
        parsed = urlparse(endpoint)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or not agent_name
            or not agent_version
        ):
            raise ValueError("Invalid Foundry intake configuration.")
        self.endpoint = endpoint.rstrip("/")
        self.agent_name = agent_name
        self.agent_version = agent_version
        self.auth_mode = auth_mode
        self.tenant_id = tenant_id
        self.managed_identity_client_id = managed_identity_client_id

    @classmethod
    def from_env(cls, tenant_id: str) -> "FoundryIntakeAgent":
        if os.getenv("VIBEFORGE_FOUNDRY_INTAKE_ENABLED") != "true":
            raise IntakeAgentError("Foundry intake is disabled.")
        try:
            mode = os.environ["FOUNDRY_AUTH_MODE"]
            if mode not in ("azure-cli", "managed-identity"):
                raise ValueError("Invalid Foundry authentication mode.")
            if mode == "azure-cli" and not os.getenv("AZURE_CONFIG_DIR"):
                raise ValueError("An isolated Azure CLI profile is required.")
            return cls(
                os.environ["FOUNDRY_PROJECT_ENDPOINT"],
                os.environ["FOUNDRY_INTAKE_AGENT_NAME"],
                os.environ["FOUNDRY_INTAKE_AGENT_VERSION"],
                mode,
                tenant_id,
                os.getenv("FOUNDRY_MANAGED_IDENTITY_CLIENT_ID") or None,
            )
        except (KeyError, ValueError) as error:
            logger.warning("Foundry intake configuration is invalid.")
            raise IntakeAgentError("Foundry intake is not configured.") from error

    def first_reply(self, idea: str) -> Message:
        credential = (
            AzureCliCredential(tenant_id=self.tenant_id)
            if self.auth_mode == "azure-cli"
            else ManagedIdentityCredential(client_id=self.managed_identity_client_id)
        )
        try:
            token = credential.get_token("https://ai.azure.com/.default").token
            response = httpx.post(
                f"{self.endpoint}/openai/v1/responses",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "agent_reference": {
                        "type": "agent_reference",
                        "name": self.agent_name,
                        "version": self.agent_version,
                    },
                    "input": [{"role": "user", "content": idea}],
                    "store": False,
                    "max_output_tokens": 1200,
                },
                timeout=60.0,
                follow_redirects=False,
            )
            response.raise_for_status()
            payload = response.json()
            reference = payload["agent_reference"]
            if (
                payload["status"] != "completed"
                or reference["name"] != self.agent_name
                or reference["version"] != self.agent_version
            ):
                raise ValueError("Unexpected Foundry response status or agent version.")
            outputs = [
                content["text"]
                for item in payload["output"]
                if item["type"] == "message" and item["role"] == "assistant"
                for content in item["content"]
                if content["type"] == "output_text"
            ]
            if len(outputs) != 1:
                raise ValueError("Expected exactly one agent reply.")
            reply = FirstReply.model_validate_json(outputs[0])
            return Message(role="assistant", content=reply.reply)
        except (AzureError, httpx.HTTPError, KeyError, TypeError, ValueError, ValidationError) as error:
            logger.warning("Foundry intake invocation failed or returned an invalid response.")
            raise IntakeAgentError("Foundry intake is temporarily unavailable.") from error
        finally:
            credential.close()
