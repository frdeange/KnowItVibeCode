import argparse
import os
import re
from uuid import UUID

import httpx
from azure.identity import AzureCliCredential

from knowit_portal.scoping import prompt_agent_definition


def provision(*, update: bool) -> None:
    endpoint = os.environ["FOUNDRY_PROJECT_ENDPOINT"].rstrip("/")
    model = os.environ["FOUNDRY_MODEL"]
    agent_name = os.environ.get("FOUNDRY_AGENT_NAME", "knowit-challenge-intake")
    if not re.fullmatch(
        r"https://[a-z0-9][a-z0-9-]*\.services\.ai\.azure\.com"
        r"/api/projects/[A-Za-z0-9-]+",
        endpoint,
        re.IGNORECASE,
    ):
        raise ValueError(
            "FOUNDRY_PROJECT_ENDPOINT must be an Azure Foundry project URL."
        )
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", agent_name):
        raise ValueError("FOUNDRY_AGENT_NAME must be a valid Foundry agent name.")
    credential = AzureCliCredential(
        subscription=str(UUID(os.environ["FOUNDRY_SUBSCRIPTION_ID"])),
    )
    token = credential.get_token("https://ai.azure.com/.default")
    headers = {"Authorization": f"Bearer {token.token}"}
    agent_url = f"{endpoint}/agents/{agent_name}"
    with httpx.Client(timeout=45) as client:
        existing = client.get(agent_url, params={"api-version": "v1"}, headers=headers)
        if existing.is_success:
            if not update:
                raise RuntimeError(
                    f"Agent {agent_name!r} already exists; no changes were made. "
                    "Use --update to create a new version."
                )
        elif existing.status_code == 404:
            if update:
                raise RuntimeError(
                    f"Agent {agent_name!r} does not exist; no changes were made."
                )
        else:
            existing.raise_for_status()
        agent_definition = {
            "description": "Conversational intake agent for KnowIt Build Studio.",
            "definition": prompt_agent_definition(model),
        }
        if update:
            created = client.post(
                agent_url,
                params={"api-version": "v1"},
                json=agent_definition,
                headers=headers,
            )
        else:
            created = client.post(
                f"{endpoint}/agents",
                params={"api-version": "v1"},
                json={"name": agent_name, **agent_definition},
                headers=headers,
            )
        created.raise_for_status()
    record = created.json()
    version = record.get("versions", {}).get("latest", {}).get("version")
    print(
        f"Created Foundry prompt agent {agent_name!r}, version {version or 'unknown'}."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--update",
        action="store_true",
        help="Create a new immutable version of an existing agent.",
    )
    provision(update=parser.parse_args().update)
