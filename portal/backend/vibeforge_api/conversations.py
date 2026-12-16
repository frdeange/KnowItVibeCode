import json
import os
from datetime import UTC, datetime
from typing import Literal, Protocol
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator

from vibeforge_api.fabric_sql import connect_to_fabric_sql


def utc_now_milliseconds() -> datetime:
    now = datetime.now(UTC)
    return now.replace(microsecond=now.microsecond // 1000 * 1000)


class Message(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)

    @field_validator("content")
    @classmethod
    def content_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Message must not be blank.")
        return value


class Brief(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(default="", max_length=120)
    problem: str = Field(default="", max_length=4000)
    users: str = Field(default="", max_length=4000)
    workflow: str = Field(default="", max_length=4000)
    data_and_integrations: str = Field(default="", max_length=4000)
    acceptance_criteria: list[str] = Field(default_factory=list, max_length=10)

    @field_validator("acceptance_criteria")
    @classmethod
    def valid_criteria(cls, criteria: list[str]) -> list[str]:
        if any(not value.strip() or len(value) > 1000 for value in criteria):
            raise ValueError("Each criterion must contain 1 to 1000 nonblank characters.")
        return criteria


class ConversationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    idea: str = Field(min_length=1, max_length=4000)

    @field_validator("idea")
    @classmethod
    def idea_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Idea must not be blank.")
        return value


class ConversationUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(ge=1)
    messages: list[Message] = Field(min_length=1, max_length=100)
    brief: Brief


class FirstReplyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(ge=1)


class Conversation(BaseModel):
    id: UUID
    version: int
    messages: list[Message]
    brief: Brief
    created_at: datetime
    updated_at: datetime


class ConversationSummary(BaseModel):
    id: UUID
    created_at: datetime
    updated_at: datetime


class ConversationStore(Protocol):
    def create(self, tenant_id: UUID, owner_id: UUID, idea: str) -> Conversation: ...

    def list_for_owner(self, tenant_id: UUID, owner_id: UUID) -> list[ConversationSummary]: ...

    def get(self, tenant_id: UUID, owner_id: UUID, conversation_id: UUID) -> Conversation | None: ...

    def update(
        self, tenant_id: UUID, owner_id: UUID, conversation_id: UUID, update: ConversationUpdate
    ) -> Conversation | None: ...


class FabricConversationStore:
    def __init__(
        self, server: str, catalog: str, managed_identity_client_id: str | None = None
    ) -> None:
        self.server = server
        self.catalog = catalog
        self.managed_identity_client_id = managed_identity_client_id

    @classmethod
    def from_env(cls) -> "FabricConversationStore":
        return cls(
            os.environ["FABRIC_SQL_SERVER"],
            os.environ["FABRIC_SQL_CATALOG"],
            os.environ.get("FABRIC_SQL_MANAGED_IDENTITY_CLIENT_ID"),
        )

    def create(self, tenant_id: UUID, owner_id: UUID, idea: str) -> Conversation:
        now = utc_now_milliseconds()
        conversation = Conversation(
            id=uuid4(),
            version=1,
            messages=[Message(role="user", content=idea)],
            brief=Brief(),
            created_at=now,
            updated_at=now,
        )
        connection = connect_to_fabric_sql(
            self.server, self.catalog, self.managed_identity_client_id
        )
        try:
            cursor = connection.cursor()
            try:
                cursor.execute(
                    """
                    INSERT INTO dbo.VibeForgeConversations
                        (ConversationId, TenantId, OwnerId, Version, MessagesJson, BriefJson,
                         CreatedAt, UpdatedAt)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(conversation.id),
                        str(tenant_id),
                        str(owner_id),
                        conversation.version,
                        json.dumps(
                            [message.model_dump() for message in conversation.messages],
                            ensure_ascii=False,
                        ),
                        conversation.brief.model_dump_json(),
                        now.replace(tzinfo=None),
                        now.replace(tzinfo=None),
                    ),
                )
                connection.commit()
            finally:
                cursor.close()
        finally:
            connection.close()
        return conversation

    def list_for_owner(self, tenant_id: UUID, owner_id: UUID) -> list[ConversationSummary]:
        connection = connect_to_fabric_sql(
            self.server, self.catalog, self.managed_identity_client_id
        )
        try:
            cursor = connection.cursor()
            try:
                cursor.execute(
                    """
                    SELECT TOP (50) ConversationId, CreatedAt, UpdatedAt
                    FROM dbo.VibeForgeConversations
                    WHERE TenantId = ? AND OwnerId = ?
                    ORDER BY UpdatedAt DESC, ConversationId DESC
                    """,
                    (str(tenant_id), str(owner_id)),
                )
                return [
                    ConversationSummary(
                        id=UUID(str(row[0])),
                        created_at=row[1].replace(tzinfo=UTC),
                        updated_at=row[2].replace(tzinfo=UTC),
                    )
                    for row in cursor.fetchall()
                ]
            finally:
                cursor.close()
        finally:
            connection.close()

    def get(
        self, tenant_id: UUID, owner_id: UUID, conversation_id: UUID
    ) -> Conversation | None:
        connection = connect_to_fabric_sql(
            self.server, self.catalog, self.managed_identity_client_id
        )
        try:
            cursor = connection.cursor()
            try:
                cursor.execute(
                    """
                    SELECT ConversationId, Version, MessagesJson, BriefJson, CreatedAt, UpdatedAt
                    FROM dbo.VibeForgeConversations
                    WHERE TenantId = ? AND OwnerId = ? AND ConversationId = ?
                    """,
                    (str(tenant_id), str(owner_id), str(conversation_id)),
                )
                row = cursor.fetchone()
                if row is None:
                    return None
                return Conversation(
                    id=UUID(str(row[0])),
                    version=int(row[1]),
                    messages=json.loads(row[2]),
                    brief=json.loads(row[3]),
                    created_at=row[4].replace(tzinfo=UTC),
                    updated_at=row[5].replace(tzinfo=UTC),
                )
            finally:
                cursor.close()
        finally:
            connection.close()

    def update(
        self, tenant_id: UUID, owner_id: UUID, conversation_id: UUID, update: ConversationUpdate
    ) -> Conversation | None:
        now = utc_now_milliseconds()
        connection = connect_to_fabric_sql(
            self.server, self.catalog, self.managed_identity_client_id
        )
        try:
            cursor = connection.cursor()
            try:
                cursor.execute(
                    """
                    UPDATE dbo.VibeForgeConversations
                    SET MessagesJson = ?, BriefJson = ?, Version = Version + 1, UpdatedAt = ?
                    OUTPUT INSERTED.CreatedAt
                    WHERE TenantId = ? AND OwnerId = ? AND ConversationId = ? AND Version = ?
                    """,
                    (
                        json.dumps(
                            [message.model_dump() for message in update.messages],
                            ensure_ascii=False,
                        ),
                        update.brief.model_dump_json(),
                        now.replace(tzinfo=None),
                        str(tenant_id),
                        str(owner_id),
                        str(conversation_id),
                        update.version,
                    ),
                )
                row = cursor.fetchone()
                connection.commit()
                if row is None:
                    return None
                return Conversation(
                    id=conversation_id,
                    version=update.version + 1,
                    messages=update.messages,
                    brief=update.brief,
                    created_at=row[0].replace(tzinfo=UTC),
                    updated_at=now,
                )
            finally:
                cursor.close()
        finally:
            connection.close()
