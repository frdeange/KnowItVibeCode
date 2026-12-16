from collections.abc import Callable
from time import time
from uuid import UUID

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from vibeforge_api.identity import EntraSettings
from vibeforge_api.main import create_app

SETTINGS = EntraSettings(UUID(int=100), UUID(int=200), UUID(int=300), UUID(int=400))
USER_ID = UUID(int=500)


@pytest.fixture(scope="module")
def key() -> rsa.RSAPrivateKey:
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def issue_token(key: rsa.RSAPrivateKey) -> Callable[..., dict[str, str]]:
    def headers(**overrides: object) -> dict[str, str]:
        now = int(time())
        claims = {
            "iss": SETTINGS.issuer,
            "aud": str(SETTINGS.api_client_id),
            "azp": str(SETTINGS.portal_client_id),
            "tid": str(SETTINGS.tenant_id),
            "oid": str(USER_ID),
            "sub": "subject",
            "iat": now,
            "nbf": now - 1,
            "exp": now + 300,
            "ver": "2.0",
            "scp": "access_as_user",
            "groups": [str(SETTINGS.pilot_group_id)],
        } | overrides
        token = jwt.encode(claims, key, algorithm="RS256", headers={"kid": "test-key"})
        return {"Authorization": f"Bearer {token}"}

    return headers


@pytest.fixture
def client(key: rsa.RSAPrivateKey) -> TestClient:
    jwk_data = jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key(), as_dict=True)
    assert isinstance(jwk_data, dict)
    jwk_data["kid"] = "test-key"
    jwk = jwt.PyJWK.from_dict(jwk_data)
    return TestClient(create_app(SETTINGS, signing_keys=lambda: [jwk]))


def test_pilot_member_can_access_api(
    client: TestClient, issue_token: Callable[..., dict[str, str]]
) -> None:
    response = client.get("/api/me", headers=issue_token())
    assert response.status_code == 200
    assert response.json() == {"object_id": str(USER_ID)}
    assert response.headers["cache-control"] == "no-store"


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
def test_invalid_tokens_are_rejected(
    client: TestClient, issue_token: Callable[..., dict[str, str]], claims: dict[str, object]
) -> None:
    assert client.get("/api/me", headers=issue_token(**claims)).status_code == 401


@pytest.mark.parametrize(
    "claims",
    [
        {"azp": str(UUID(int=301))},
        {"scp": None, "idtyp": "app"},
        {"scp": "read_only"},
        {"groups": []},
        {"groups": None},
        {"_claim_names": {"groups": "src1"}},
        {"hasgroups": True},
    ],
)
def test_valid_token_without_verified_pilot_access_is_forbidden(
    client: TestClient, issue_token: Callable[..., dict[str, str]], claims: dict[str, object]
) -> None:
    assert client.get("/api/me", headers=issue_token(**claims)).status_code == 403


def test_anonymous_and_wrong_signature_are_rejected(
    client: TestClient, issue_token: Callable[..., dict[str, str]]
) -> None:
    assert client.get("/api/me").status_code == 401
    token = issue_token()["Authorization"].removeprefix("Bearer ")
    claims = jwt.decode(token, options={"verify_signature": False})
    other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    invalid = jwt.encode(claims, other_key, algorithm="RS256", headers={"kid": "test-key"})
    assert client.get("/api/me", headers={"Authorization": f"Bearer {invalid}"}).status_code == 401


def test_identity_key_service_failure_is_not_access(
    issue_token: Callable[..., dict[str, str]],
) -> None:
    def unavailable() -> list[jwt.PyJWK]:
        raise jwt.PyJWKClientConnectionError("simulated failure")

    client = TestClient(create_app(SETTINGS, signing_keys=unavailable))
    assert client.get("/api/me", headers=issue_token()).status_code == 503


def test_unknown_key_does_not_trigger_extra_key_fetches(
    key: rsa.RSAPrivateKey, issue_token: Callable[..., dict[str, str]]
) -> None:
    jwk_data = jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key(), as_dict=True)
    assert isinstance(jwk_data, dict)
    jwk_data["kid"] = "different-key"
    jwk = jwt.PyJWK.from_dict(jwk_data)
    calls = 0

    def cached_keys() -> list[jwt.PyJWK]:
        nonlocal calls
        calls += 1
        return [jwk]

    client = TestClient(create_app(SETTINGS, signing_keys=cached_keys))
    assert client.get("/api/me", headers=issue_token()).status_code == 401
    assert calls == 1
