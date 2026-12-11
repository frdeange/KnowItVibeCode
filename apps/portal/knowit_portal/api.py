import logging
import os
from collections.abc import Callable
from json import JSONDecodeError
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, FastAPI, HTTPException, Response, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from knowit_portal.chat_api import Clarify, chat_router
from knowit_portal.identity import (
    Employee,
    EntraSettings,
    PortalAccessDenied,
    Role,
    identify_employee,
)
from knowit_portal.scoping import FoundryPromptAgent

logger = logging.getLogger(__name__)
bearer = HTTPBearer(auto_error=False)


class EmployeeView(BaseModel):
    tenant_id: UUID
    object_id: UUID
    roles: tuple[Role, ...]


def unauthorized() -> HTTPException:
    return HTTPException(
        401, "A valid Entra access token is required.", {"WWW-Authenticate": "Bearer"}
    )


def create_app(
    settings: EntraSettings,
    *,
    signing_keys: Callable[[], list[jwt.PyJWK]] | None = None,
    clarify: Clarify | None = None,
) -> FastAPI:
    keys = settings.signing_keys() if signing_keys is None else signing_keys
    app = FastAPI(title="KnowItVibeCode Portal")

    def current_employee(
        credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer)],
    ) -> Employee:
        if credentials is None:
            raise unauthorized()
        try:
            return identify_employee(credentials.credentials, settings, keys)
        except jwt.InvalidTokenError as error:
            raise unauthorized() from error
        except PortalAccessDenied as error:
            raise HTTPException(
                403, "The portal client, delegated scope, or role is not allowed."
            ) from error
        except (jwt.PyJWKClientError, jwt.PyJWKSetError, JSONDecodeError) as error:
            logger.error(
                "Microsoft Entra signing keys are unavailable (%s)",
                type(error).__name__,
            )
            raise HTTPException(
                503, "Entra signing keys are temporarily unavailable."
            ) from error

    @app.get("/api/me")
    def me(
        employee: Annotated[Employee, Depends(current_employee)], response: Response
    ) -> EmployeeView:
        response.headers["Cache-Control"] = "no-store"
        return EmployeeView(
            tenant_id=employee.tenant_id,
            object_id=employee.object_id,
            roles=employee.roles,
        )

    def authorize_creator(
        employee: Annotated[Employee, Depends(current_employee)],
    ) -> None:
        if not {Role.CREATOR, Role.PLATFORM_OWNER}.intersection(employee.roles):
            raise HTTPException(403, "The Creator or PlatformOwner role is required.")

    app.include_router(chat_router(clarify, authorize_creator))
    return app


def app_from_environment() -> FastAPI:
    settings = EntraSettings.from_env()
    scoping = (
        FoundryPromptAgent.from_env() if "FOUNDRY_AGENT_NAME" in os.environ else None
    )
    return create_app(settings, clarify=scoping.clarify if scoping else None)
