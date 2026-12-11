import os
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID

import jwt

DELEGATED_SCOPE = "access_as_user"


class Role(StrEnum):
    CREATOR = "Creator"
    REVIEWER = "Reviewer"
    PLATFORM_OWNER = "PlatformOwner"


@dataclass(frozen=True)
class EntraSettings:
    tenant_id: UUID
    api_client_id: UUID
    portal_client_id: UUID

    def __post_init__(self) -> None:
        if self.api_client_id == self.portal_client_id:
            raise ValueError(
                "The portal and API must use separate Entra registrations."
            )

    @classmethod
    def from_env(cls) -> "EntraSettings":
        return cls(
            tenant_id=UUID(os.environ["AZURE_TENANT_ID"]),
            api_client_id=UUID(os.environ["ENTRA_API_CLIENT_ID"]),
            portal_client_id=UUID(os.environ["ENTRA_PORTAL_CLIENT_ID"]),
        )

    @property
    def issuer(self) -> str:
        return f"https://login.microsoftonline.com/{self.tenant_id}/v2.0"

    def signing_keys(self) -> Callable[[], list[jwt.PyJWK]]:
        url = f"https://login.microsoftonline.com/{self.tenant_id}/discovery/v2.0/keys"
        return jwt.PyJWKClient(url, timeout=5).get_signing_keys


@dataclass(frozen=True)
class Employee:
    tenant_id: UUID
    object_id: UUID
    roles: tuple[Role, ...]


class PortalAccessDenied(Exception):
    """The token is valid but does not authorize an employee in this portal."""


def identify_employee(
    token: str, settings: EntraSettings, signing_keys: Callable[[], list[jwt.PyJWK]]
) -> Employee:
    header = jwt.get_unverified_header(token)
    kid = header.get("kid")
    if header.get("alg") != "RS256" or not isinstance(kid, str) or not kid:
        raise jwt.InvalidTokenError("Unsupported signing key.")

    # Use the cached set; an unrecognized kid must not force a network refresh.
    key = next(
        (
            key
            for key in signing_keys()
            if key.key_id == kid and key.algorithm_name == "RS256"
        ),
        None,
    )
    if key is None:
        raise jwt.InvalidTokenError("Unknown signing key.")

    claims = jwt.decode(
        token,
        key,
        algorithms=["RS256"],
        audience=str(settings.api_client_id),
        issuer=settings.issuer,
        options={"require": ["exp", "nbf", "iat", "sub"], "strict_aud": True},
        leeway=30,
    )
    if claims.get("ver") != "2.0" or claims.get("tid") != str(settings.tenant_id):
        raise jwt.InvalidTokenError("Unexpected token version or tenant.")
    oid = claims.get("oid")
    if not isinstance(oid, str):
        raise jwt.InvalidTokenError("Missing employee object ID.")
    try:
        employee_id = UUID(oid)
    except ValueError as error:
        raise jwt.InvalidTokenError("Invalid employee object ID.") from error

    scope = claims.get("scp")
    if (
        claims.get("idtyp") == "app"
        or claims.get("azp") != str(settings.portal_client_id)
        or not isinstance(scope, str)
        or DELEGATED_SCOPE not in scope.split()
    ):
        raise PortalAccessDenied()

    assignments = claims.get("roles")
    roles = tuple(
        role for role in Role if isinstance(assignments, list) and role in assignments
    )
    if not roles:
        raise PortalAccessDenied()
    return Employee(settings.tenant_id, employee_id, roles)
