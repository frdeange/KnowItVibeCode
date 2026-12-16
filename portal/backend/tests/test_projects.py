from collections.abc import Callable
from datetime import UTC, datetime
from time import time
from unittest.mock import MagicMock
from uuid import UUID, uuid4

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from vibeforge_api.conversations import (
    Brief,
    Conversation,
    ConversationSummary,
    ConversationUpdate,
    FabricConversationStore,
    Message,
)
from vibeforge_api.identity import EntraSettings
from vibeforge_api.intake_agent import IntakeAgentError
from vibeforge_api.main import create_app
from vibeforge_api.projects import Project, ProjectCreate

SETTINGS = EntraSettings(UUID(int=100), UUID(int=200), UUID(int=300), UUID(int=400))
USER_ID = UUID(int=500)


class FakeProjectStore:
    def __init__(self) -> None:
        self.owners: list[UUID] = []
        self.projects: list[Project] = []
        self.project_owners: dict[UUID, UUID] = {}

    def list_for_owner(self, owner_id: UUID) -> list[Project]:
        self.owners.append(owner_id)
        return [
            project for project in self.projects if self.project_owners[project.id] == owner_id
        ]

    def create_for_owner(self, owner_id: UUID, project: ProjectCreate) -> Project:
        self.owners.append(owner_id)
        created = Project(
            id=UUID(int=600),
            title=project.title,
            description=project.description,
            status="Draft",
            created_at=datetime.now(UTC),
        )
        self.projects.append(created)
        self.project_owners[created.id] = owner_id
        return created


@pytest.fixture
def issue_token(key: rsa.RSAPrivateKey) -> Callable[..., dict[str, str]]:
    def headers(user_id: UUID = USER_ID) -> dict[str, str]:
        now = int(time())
        token = jwt.encode(
            {
                "iss": SETTINGS.issuer,
                "aud": str(SETTINGS.api_client_id),
                "azp": str(SETTINGS.portal_client_id),
                "tid": str(SETTINGS.tenant_id),
                "oid": str(user_id),
                "sub": "subject",
                "iat": now,
                "nbf": now - 1,
                "exp": now + 300,
                "ver": "2.0",
                "scp": "access_as_user",
                "groups": [str(SETTINGS.pilot_group_id)],
            },
            key,
            algorithm="RS256",
            headers={"kid": "test-key"},
        )
        return {"Authorization": f"Bearer {token}"}

    return headers


@pytest.fixture(scope="module")
def key() -> rsa.RSAPrivateKey:
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def project_setup(
    key: rsa.RSAPrivateKey,
) -> tuple[TestClient, FakeProjectStore]:
    jwk_data = jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key(), as_dict=True)
    assert isinstance(jwk_data, dict)
    jwk_data["kid"] = "test-key"
    jwk = jwt.PyJWK.from_dict(jwk_data)
    store = FakeProjectStore()
    app = create_app(SETTINGS, signing_keys=lambda: [jwk], project_store=store)
    return TestClient(app), store


def test_project_draft_creation_and_listing_are_scoped_to_authenticated_owner(
    project_setup: tuple[TestClient, FakeProjectStore],
    issue_token: Callable[..., dict[str, str]],
) -> None:
    client, store = project_setup
    headers = issue_token()

    created = client.post(
        "/api/projects",
        headers=headers,
        json={"title": "  Team onboarding  ", "description": "Improve the first week."},
    )
    assert created.status_code == 201
    assert created.json()["title"] == "Team onboarding"
    assert created.json()["status"] == "Draft"
    assert store.owners == [USER_ID]

    listed = client.get("/api/projects", headers=headers)
    assert listed.status_code == 200
    assert [project["id"] for project in listed.json()] == [created.json()["id"]]
    assert store.owners == [USER_ID, USER_ID]
    assert listed.headers["cache-control"] == "no-store"

    other_owner = client.get("/api/projects", headers=issue_token(UUID(int=501)))
    assert other_owner.status_code == 200
    assert other_owner.json() == []
    assert store.owners[-1] == UUID(int=501)


def test_project_endpoints_reject_anonymous_and_invalid_requests(
    project_setup: tuple[TestClient, FakeProjectStore],
    issue_token: Callable[..., dict[str, str]],
) -> None:
    client, store = project_setup

    assert client.get("/api/projects").status_code == 401
    assert (
        client.post("/api/projects", headers=issue_token(), json={"title": "  "}).status_code
        == 422
    )
    assert (
        client.post(
            "/api/projects",
            headers=issue_token(),
            json={"title": "A project", "owner_id": str(UUID(int=999))},
        ).status_code
        == 422
    )
    assert store.owners == []


class FakeConversationStore:
    def __init__(self) -> None:
        self.rows: dict[UUID, tuple[UUID, UUID, Conversation]] = {}

    def create(self, tenant_id: UUID, owner_id: UUID, idea: str) -> Conversation:
        now = datetime.now(UTC)
        conversation = Conversation(
            id=uuid4(),
            version=1,
            messages=[Message(role="user", content=idea)],
            brief=Brief(),
            created_at=now,
            updated_at=now,
        )
        self.rows[conversation.id] = (tenant_id, owner_id, conversation)
        return conversation

    def list_for_owner(self, tenant_id: UUID, owner_id: UUID) -> list[ConversationSummary]:
        matching = [
            row[2] for row in self.rows.values() if row[:2] == (tenant_id, owner_id)
        ]
        matching.sort(key=lambda conversation: (conversation.updated_at, conversation.id), reverse=True)
        return [
            ConversationSummary(
                id=conversation.id, created_at=conversation.created_at,
                updated_at=conversation.updated_at,
            )
            for conversation in matching[:50]
        ]

    def get(
        self, tenant_id: UUID, owner_id: UUID, conversation_id: UUID
    ) -> Conversation | None:
        row = self.rows.get(conversation_id)
        if row is None or row[:2] != (tenant_id, owner_id):
            return None
        return row[2]

    def update(
        self, tenant_id: UUID, owner_id: UUID, conversation_id: UUID, update: ConversationUpdate
    ) -> Conversation | None:
        old = self.get(tenant_id, owner_id, conversation_id)
        if old is None or old.version != update.version:
            return None
        updated = old.model_copy(
            update={
                "version": old.version + 1,
                "messages": update.messages,
                "brief": update.brief,
                "updated_at": datetime.now(UTC),
            }
        )
        self.rows[conversation_id] = (tenant_id, owner_id, updated)
        return updated


def test_conversation_can_start_without_project_name_and_remains_owner_scoped(
    project_setup: tuple[TestClient, FakeProjectStore],
    issue_token: Callable[..., dict[str, str]],
) -> None:
    client, _ = project_setup
    client.app.state.conversation_store = FakeConversationStore()
    headers = issue_token()
    created = client.post("/api/conversations", headers=headers, json={"idea": "Plan a rota"})
    assert created.status_code == 201
    assert created.headers["cache-control"] == "no-store"
    assert created.json()["messages"] == [{"role": "user", "content": "Plan a rota"}]
    conversation_id = created.json()["id"]

    saved = client.put(
        f"/api/conversations/{conversation_id}",
        headers=headers,
        json={
            "version": 1,
            "messages": [{"role": "user", "content": "Plan a rota"}],
            "brief": {"problem": "A team needs to coordinate shifts."},
        },
    )
    assert saved.status_code == 200
    assert saved.json()["version"] == 2
    resumed = client.get(f"/api/conversations/{conversation_id}", headers=headers)
    assert resumed.json()["brief"]["problem"] == "A team needs to coordinate shifts."

    other = issue_token(UUID(int=501))
    assert client.get(f"/api/conversations/{conversation_id}", headers=other).status_code == 404
    assert client.put(
        f"/api/conversations/{conversation_id}",
        headers=other,
        json={"version": 2, "messages": [{"role": "user", "content": "x"}], "brief": {}},
    ).status_code == 409
    assert client.put(
        f"/api/conversations/{conversation_id}",
        headers=headers,
        json={"version": 1, "messages": [{"role": "user", "content": "old"}], "brief": {}},
    ).status_code == 409
    assert (
        client.get(f"/api/conversations/{conversation_id}", headers=headers).json()
        == resumed.json()
    )


def test_conversation_endpoints_reject_anonymous_and_invalid_requests(
    project_setup: tuple[TestClient, FakeProjectStore],
    issue_token: Callable[..., dict[str, str]],
) -> None:
    client, _ = project_setup
    store = FakeConversationStore()
    client.app.state.conversation_store = store
    assert client.post("/api/conversations", json={"idea": "A private idea"}).status_code == 401
    assert (
        client.post("/api/conversations", headers=issue_token(), json={"idea": "  "}).status_code
        == 422
    )
    assert (
        client.post(
            "/api/conversations", headers=issue_token(), json={"idea": "x" * 4001}
        ).status_code
        == 422
    )
    assert client.post(
        "/api/conversations",
        headers=issue_token(),
        json={"idea": "A private idea", "owner_id": str(UUID(int=501))},
    ).status_code == 422
    assert not store.rows


def test_conversation_list_is_scoped_and_contains_no_message_content(
    project_setup: tuple[TestClient, FakeProjectStore],
    issue_token: Callable[..., dict[str, str]],
) -> None:
    client, _ = project_setup
    store = FakeConversationStore()
    client.app.state.conversation_store = store
    own = store.create(SETTINGS.tenant_id, USER_ID, "Private idea")
    store.create(SETTINGS.tenant_id, UUID(int=501), "Another owner")
    store.create(UUID(int=999), USER_ID, "Another tenant")
    assert client.get("/api/conversations").status_code == 401
    response = client.get("/api/conversations", headers=issue_token())
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == str(own.id)
    assert set(response.json()[0]) == {"id", "created_at", "updated_at"}


def test_fabric_conversation_list_uses_tenant_and_owner_predicate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    connection = MagicMock()
    cursor = connection.cursor.return_value
    cursor.fetchall.return_value = []
    monkeypatch.setattr("vibeforge_api.conversations.connect_to_fabric_sql", lambda *_: connection)
    store = FabricConversationStore("server", "portal")
    assert store.list_for_owner(SETTINGS.tenant_id, USER_ID) == []
    query, parameters = cursor.execute.call_args.args
    assert "WHERE TenantId = ? AND OwnerId = ?" in query
    assert parameters == (str(SETTINGS.tenant_id), str(USER_ID))


def test_first_agent_reply_is_owned_persisted_and_cannot_be_forged(
    project_setup: tuple[TestClient, FakeProjectStore],
    issue_token: Callable[..., dict[str, str]],
) -> None:
    client, _ = project_setup
    store = FakeConversationStore()
    client.app.state.conversation_store = store
    agent = MagicMock()
    agent.first_reply.return_value = Message(role="assistant", content="Who will use it?")
    client.app.state.intake_agent = agent
    headers = issue_token()
    created = client.post("/api/conversations", headers=headers, json={"idea": "A rota"})
    conversation_id = created.json()["id"]
    path = f"/api/conversations/{conversation_id}"
    forged = client.put(
        path,
        headers=headers,
        json={
            "version": 1,
            "messages": [
                {"role": "user", "content": "A rota"},
                {"role": "assistant", "content": "Forged"},
            ],
            "brief": {},
        },
    )
    assert forged.status_code == 409
    assert client.post(f"{path}/first-reply", json={"version": 1}).status_code == 401
    assert client.post(
        f"{path}/first-reply", headers=issue_token(UUID(int=501)), json={"version": 1}
    ).status_code == 409
    agent.first_reply.assert_not_called()
    replied = client.post(f"{path}/first-reply", headers=headers, json={"version": 1})
    assert replied.status_code == 200
    assert replied.headers["cache-control"] == "no-store"
    assert replied.json()["version"] == 2
    assert replied.json()["messages"][-1] == {
        "role": "assistant",
        "content": "Who will use it?",
    }
    assert client.get(path, headers=headers).json() == replied.json()
    assert client.post(
        f"{path}/first-reply", headers=headers, json={"version": 2}
    ).status_code == 409
    agent.first_reply.assert_called_once_with("A rota")


def test_agent_failure_and_concurrent_update_preserve_saved_draft(
    project_setup: tuple[TestClient, FakeProjectStore],
    issue_token: Callable[..., dict[str, str]],
) -> None:
    client, _ = project_setup
    store = FakeConversationStore()
    client.app.state.conversation_store = store
    agent = MagicMock()
    client.app.state.intake_agent = agent
    headers = issue_token()
    created = client.post("/api/conversations", headers=headers, json={"idea": "A rota"}).json()
    path = f"/api/conversations/{created['id']}"
    agent.first_reply.side_effect = IntakeAgentError("unavailable")
    response = client.post(f"{path}/first-reply", headers=headers, json={"version": 1})
    assert response.status_code == 503
    assert client.get(path, headers=headers).json() == created

    def update_during_reply(idea: str) -> Message:
        assert idea == "A rota"
        changed = client.put(
            path,
            headers=headers,
            json={
                "version": 1,
                "messages": created["messages"],
                "brief": {"problem": "An edited draft"},
            },
        )
        assert changed.status_code == 200
        return Message(role="assistant", content="Who will use it?")

    agent.first_reply.side_effect = update_during_reply
    assert client.post(
        f"{path}/first-reply", headers=headers, json={"version": 1}
    ).status_code == 409
    saved = client.get(path, headers=headers).json()
    assert saved["messages"] == created["messages"]
    assert saved["brief"]["problem"] == "An edited draft"


def test_fabric_conversation_store_scopes_writes_and_propagates_failures(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    connection = MagicMock()
    cursor = connection.cursor.return_value
    monkeypatch.setattr(
        "vibeforge_api.conversations.connect_to_fabric_sql",
        lambda *_: connection,
    )
    store = FabricConversationStore("server", "portal")
    conversation_id = UUID(int=700)
    update = ConversationUpdate(
        version=3,
        messages=[Message(role="user", content="synthetic")],
        brief=Brief(),
    )
    cursor.fetchone.return_value = None
    assert store.update(SETTINGS.tenant_id, USER_ID, conversation_id, update) is None
    query, parameters = cursor.execute.call_args.args
    assert "WHERE TenantId = ? AND OwnerId = ? AND ConversationId = ? AND Version = ?" in query
    assert parameters[-4:] == (str(SETTINGS.tenant_id), str(USER_ID), str(conversation_id), 3)

    cursor.execute.side_effect = RuntimeError("Storage unavailable")
    with pytest.raises(RuntimeError, match="Storage unavailable"):
        store.create(SETTINGS.tenant_id, USER_ID, "synthetic")
    assert cursor.close.called
    assert connection.close.called
