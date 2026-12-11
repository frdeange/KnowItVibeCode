from collections.abc import AsyncIterator, Callable
from time import time
from uuid import UUID

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from httpx import ASGITransport, AsyncClient

from knowit_portal.api import create_app
from knowit_portal.identity import EntraSettings

SETTINGS = EntraSettings(UUID(int=100), UUID(int=200), UUID(int=300))
EMPLOYEE_ID = UUID(int=400)
pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(scope="module")
def key() -> rsa.RSAPrivateKey:
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def issue_token(key: rsa.RSAPrivateKey) -> Callable[..., dict[str, str]]:
    def headers(
        *,
        signing_key: rsa.RSAPrivateKey = key,
        kid: str = "test-key",
        **overrides: object,
    ) -> dict[str, str]:
        now = int(time())
        claims = {
            "iss": SETTINGS.issuer,
            "aud": str(SETTINGS.api_client_id),
            "azp": str(SETTINGS.portal_client_id),
            "tid": str(SETTINGS.tenant_id),
            "oid": str(EMPLOYEE_ID),
            "sub": "subject-for-the-test-app",
            "iat": now,
            "nbf": now - 1,
            "exp": now + 300,
            "ver": "2.0",
            "scp": "access_as_user",
            "roles": ["Reviewer"],
            "preferred_username": "renamable@example.invalid",
        } | overrides
        token = jwt.encode(claims, signing_key, algorithm="RS256", headers={"kid": kid})
        return {"Authorization": f"Bearer {token}"}

    return headers


@pytest.fixture
async def client(key: rsa.RSAPrivateKey) -> AsyncIterator[AsyncClient]:
    jwk_data = jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key(), as_dict=True)
    assert isinstance(jwk_data, dict)
    jwk_data["kid"] = "test-key"
    jwk = jwt.PyJWK.from_dict(jwk_data)
    app = create_app(SETTINGS, signing_keys=lambda: [jwk])
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        yield client


async def test_identity_and_roles_use_signed_immutable_claims(
    client: AsyncClient, issue_token: Callable[..., dict[str, str]]
) -> None:
    first = await client.get("/api/me", headers=issue_token())
    second = await client.get(
        "/api/me", headers=issue_token(preferred_username="renamed@example.invalid")
    )
    assert first.status_code == second.status_code == 200
    assert first.headers["Cache-Control"] == "no-store"
    assert (
        first.json()
        == second.json()
        == {
            "tenant_id": str(SETTINGS.tenant_id),
            "object_id": str(EMPLOYEE_ID),
            "roles": ["Reviewer"],
        }
    )


@pytest.mark.parametrize(
    "claims",
    [
        {"aud": str(UUID(int=201))},
        {"iss": "https://login.microsoftonline.com/other/v2.0"},
        {"tid": str(UUID(int=101))},
        {"ver": "1.0"},
        {"oid": None},
        {"iat": 1, "nbf": 1, "exp": 2},
    ],
)
async def test_rejects_tokens_outside_api_identity_boundary(
    client: AsyncClient,
    issue_token: Callable[..., dict[str, str]],
    claims: dict[str, object],
) -> None:
    response = await client.get("/api/me", headers=issue_token(**claims))
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


async def test_rejects_anonymous_and_wrong_signature(
    client: AsyncClient, issue_token: Callable[..., dict[str, str]]
) -> None:
    other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    assert (await client.get("/api/me")).status_code == 401
    assert (
        await client.get("/api/me", headers=issue_token(signing_key=other_key))
    ).status_code == 401


async def test_chat_requires_creator_and_does_not_fake_unconfigured_agent(
    client: AsyncClient, issue_token: Callable[..., dict[str, str]]
) -> None:
    challenge = {"messages": [{"role": "user", "content": "Build a cube viewer."}]}
    path = "/api/challenge/chat"
    assert (await client.post(path, json=challenge)).status_code == 401
    assert (
        await client.post(path, json=challenge, headers=issue_token())
    ).status_code == 403
    allowed = await client.post(
        path, json=challenge, headers=issue_token(roles=["Creator"])
    )
    assert allowed.status_code == 503
    assert allowed.json() == {"detail": "The challenge agent has not been configured."}


async def test_unknown_signing_key_does_not_trigger_a_network_refresh(
    key: rsa.RSAPrivateKey, issue_token: Callable[..., dict[str, str]]
) -> None:
    jwk_data = jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key(), as_dict=True)
    assert isinstance(jwk_data, dict)
    jwk_data["kid"] = "test-key"
    jwk = jwt.PyJWK.from_dict(jwk_data)
    calls = 0

    def cached_keys() -> list[jwt.PyJWK]:
        nonlocal calls
        calls += 1
        return [jwk]

    app = create_app(SETTINGS, signing_keys=cached_keys)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        response = await client.get("/api/me", headers=issue_token(kid="unknown-key"))
    assert response.status_code == 401
    assert calls == 1


@pytest.mark.parametrize(
    "claims",
    [
        {"azp": str(UUID(int=301))},
        {"scp": None, "idtyp": "app"},
        {"scp": "read_only"},
        {"roles": ["NotAPlatformRole"]},
    ],
)
async def test_valid_token_cannot_grant_unassigned_portal_access(
    client: AsyncClient,
    issue_token: Callable[..., dict[str, str]],
    claims: dict[str, object],
) -> None:
    assert (
        await client.get("/api/me", headers=issue_token(**claims))
    ).status_code == 403


async def test_key_service_failure_is_not_an_authorization_success(
    issue_token: Callable[..., dict[str, str]],
) -> None:
    def unavailable() -> list[jwt.PyJWK]:
        raise jwt.PyJWKClientConnectionError("simulated failure")

    app = create_app(SETTINGS, signing_keys=unavailable)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        assert (await client.get("/api/me", headers=issue_token())).status_code == 503


def test_settings_read_the_explicit_gps_tenant_from_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AZURE_TENANT_ID", str(SETTINGS.tenant_id))
    monkeypatch.setenv("ENTRA_API_CLIENT_ID", str(SETTINGS.api_client_id))
    monkeypatch.setenv("ENTRA_PORTAL_CLIENT_ID", str(SETTINGS.portal_client_id))
    assert EntraSettings.from_env() == SETTINGS
