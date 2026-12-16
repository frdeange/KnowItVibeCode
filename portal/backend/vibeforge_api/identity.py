import os
from collections.abc import Callable
from dataclasses import dataclass
from uuid import UUID

import jwt


@dataclass(frozen=True)
class EntraSettings:
    tenant_id: UUID
    api_client_id: UUID
    portal_client_id: UUID
    pilot_group_id: UUID

    def __post_init__(self) -> None:
        if self.api_client_id == self.portal_client_id:
            raise ValueError("The portal and API require separate app registrations.")

    @classmethod
    def from_env(cls) -> "EntraSettings":
        return cls(
            tenant_id=UUID(os.environ["AZURE_TENANT_ID"]),
            api_client_id=UUID(os.environ["ENTRA_API_CLIENT_ID"]),
            portal_client_id=UUID(os.environ["ENTRA_PORTAL_CLIENT_ID"]),
            pilot_group_id=UUID(os.environ["VIBEFORGE_PORTAL_PILOT_GROUP_ID"]),
        )

    @property
    def issuer(self) -> str:
        return f"https://login.microsoftonline.com/{self.tenant_id}/v2.0"

    def signing_keys(self) -> Callable[[], list[jwt.PyJWK]]:
        url = f"https://login.microsoftonline.com/{self.tenant_id}/discovery/v2.0/keys"
        return jwt.PyJWKClient(url, timeout=5).get_signing_keys


class PortalAccessDenied(Exception):
    """A valid token does not grant pilot access."""


def identify_employee(
    token: str, settings: EntraSettings, signing_keys: Callable[[], list[jwt.PyJWK]]
) -> UUID:
    header = jwt.get_unverified_header(token)
    kid = header.get("kid")
    if header.get("alg") != "RS256" or not isinstance(kid, str) or not kid:
        raise jwt.InvalidTokenError("Unsupported signing key.")

    # Do not refresh the key set on every unknown kid.
    key = next(
        (key for key in signing_keys() if key.key_id == kid and key.algorithm_name == "RS256"),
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
    try:
        employee_id = UUID(claims["oid"])
    except (KeyError, ValueError, TypeError, AttributeError) as error:
        raise jwt.InvalidTokenError("Invalid employee object ID.") from error

    scope = claims.get("scp")
    groups = claims.get("groups")
    if (
        claims.get("idtyp") == "app"
        or claims.get("azp") != str(settings.portal_client_id)
        or not isinstance(scope, str)
        or "access_as_user" not in scope.split()
        or "_claim_names" in claims
        or "hasgroups" in claims
        or not isinstance(groups, list)
        or str(settings.pilot_group_id) not in groups
    ):
        raise PortalAccessDenied()
    return employee_id
