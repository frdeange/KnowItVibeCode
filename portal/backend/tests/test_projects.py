from collections.abc import Callable
from datetime import UTC, datetime
from time import time
from uuid import UUID

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from vibeforge_api.identity import EntraSettings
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
