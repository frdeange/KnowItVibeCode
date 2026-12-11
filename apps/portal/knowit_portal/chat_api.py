import os
from collections.abc import Callable
from secrets import compare_digest
from typing import Annotated

from fastapi import APIRouter, FastAPI, HTTPException, Request, Response, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.middleware.trustedhost import TrustedHostMiddleware

from knowit_portal.scoping import (
    FoundryPromptAgent,
    FoundryScoping,
    ScopeReply,
    ScopeRequest,
    ScopeUnavailable,
)

SCOPING_PATH = "/api/challenge/chat"
bearer = HTTPBearer(auto_error=False)
Clarify = Callable[[ScopeRequest], ScopeReply]


def chat_router(clarify: Clarify | None, authorize: Callable[..., None]) -> APIRouter:
    router = APIRouter()

    @router.post(SCOPING_PATH, dependencies=[Security(authorize)])
    def chat(turn: ScopeRequest, response: Response) -> ScopeReply:
        if clarify is None:
            raise HTTPException(503, "The challenge agent has not been configured.")
        if len(turn.messages) % 2 == 0 or any(
            message.role != ("assistant" if index % 2 else "user")
            for index, message in enumerate(turn.messages)
        ):
            raise HTTPException(
                422,
                "Alternate employee and agent messages, ending with the employee.",
            )
        try:
            result = clarify(turn)
        except ScopeUnavailable as error:
            raise HTTPException(
                503, "The challenge agent could not respond. Try again."
            ) from error
        response.headers["Cache-Control"] = "no-store"
        return result

    return router


def local_chat_from_environment() -> FastAPI:
    """Separate, loopback-only harness; not part of the authenticated portal."""
    code = os.environ["KNOWIT_LOCAL_CHAT_CODE"]
    if len(code) < 32 or not code.isascii():
        raise ValueError(
            "Set KNOWIT_LOCAL_CHAT_CODE to a high-entropy ASCII development code."
        )
    if "FOUNDRY_AGENT_NAME" in os.environ:
        clarify = FoundryPromptAgent.from_env(local=True).clarify
    else:
        clarify = FoundryScoping.from_env(local=True).clarify
    app = FastAPI(title="KnowIt Build Studio (local chat)")
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1"])

    def authorize(
        request: Request,
        credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer)],
    ) -> None:
        if (
            request.client is None
            or request.client.host != "127.0.0.1"
            or credentials is None
            or not compare_digest(
                credentials.credentials.encode("utf-8"), code.encode("ascii")
            )
        ):
            raise HTTPException(401, "A valid local access code is required.")

    app.include_router(chat_router(clarify, authorize))
    return app
