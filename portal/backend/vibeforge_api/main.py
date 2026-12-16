import logging
from collections.abc import Callable
from pathlib import Path
from typing import Annotated
from uuid import UUID

import jwt
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from vibeforge_api.identity import EntraSettings, PortalAccessDenied, identify_employee
from vibeforge_api.projects import (
    FabricProjectStore,
    Project,
    ProjectCreate,
    ProjectStore,
)

logger = logging.getLogger(__name__)


class CurrentUser(BaseModel):
    object_id: UUID


def create_app(
    settings: EntraSettings,
    signing_keys: Callable[[], list[jwt.PyJWK]] | None = None,
    project_store: ProjectStore | None = None,
) -> FastAPI:
    app = FastAPI(title="VibeForge Portal API", docs_url=None, redoc_url=None, openapi_url=None)
    bearer = HTTPBearer(auto_error=False)
    keys = signing_keys if signing_keys is not None else settings.signing_keys()
    app.state.project_store = project_store

    def require_current_user(
        response: Response,
        credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    ) -> CurrentUser:
        response.headers["Cache-Control"] = "no-store"
        if credentials is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required.",
                headers={"WWW-Authenticate": "Bearer", "Cache-Control": "no-store"},
            )
        try:
            employee_id = identify_employee(credentials.credentials, settings, keys)
        except jwt.PyJWKClientError as error:
            logger.exception("Unable to retrieve Entra signing keys.")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Identity verification is temporarily unavailable.",
                headers={"Cache-Control": "no-store"},
            ) from error
        except jwt.InvalidTokenError as error:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid access token.",
                headers={"WWW-Authenticate": "Bearer", "Cache-Control": "no-store"},
            ) from error
        except PortalAccessDenied as error:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Pilot access is required, or group membership could not be verified.",
                headers={"Cache-Control": "no-store"},
            ) from error
        return CurrentUser(object_id=employee_id)

    def get_project_store() -> ProjectStore:
        if app.state.project_store is None:
            app.state.project_store = FabricProjectStore.from_env()
        return app.state.project_store

    @app.get("/api/me", response_model=CurrentUser)
    def me(
        current_user: Annotated[CurrentUser, Depends(require_current_user)],
    ) -> CurrentUser:
        return current_user

    @app.get("/api/projects", response_model=list[Project])
    def list_projects(
        current_user: Annotated[CurrentUser, Depends(require_current_user)],
        store: Annotated[ProjectStore, Depends(get_project_store)],
    ) -> list[Project]:
        return store.list_for_owner(current_user.object_id)

    @app.post("/api/projects", response_model=Project, status_code=status.HTTP_201_CREATED)
    def create_project(
        project: ProjectCreate,
        current_user: Annotated[CurrentUser, Depends(require_current_user)],
        store: Annotated[ProjectStore, Depends(get_project_store)],
    ) -> Project:
        return store.create_for_owner(current_user.object_id, project)

    return app


def create_configured_app() -> FastAPI:
    load_dotenv(Path(__file__).resolve().parents[3] / ".env")
    return create_app(EntraSettings.from_env())
