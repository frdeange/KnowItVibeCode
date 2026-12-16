import os
from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator

from vibeforge_api.fabric_sql import connect_to_fabric_sql


class ProjectCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=4000)

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        title = value.strip()
        if not title:
            raise ValueError("Title must not be blank.")
        return title


class Project(BaseModel):
    id: UUID
    title: str
    description: str
    status: str
    created_at: datetime


class ProjectStore(Protocol):
    def list_for_owner(self, owner_id: UUID) -> list[Project]: ...

    def create_for_owner(self, owner_id: UUID, project: ProjectCreate) -> Project: ...


class FabricProjectStore:
    def __init__(
        self, server: str, catalog: str, managed_identity_client_id: str | None = None
    ) -> None:
        self.server = server
        self.catalog = catalog
        self.managed_identity_client_id = managed_identity_client_id

    @classmethod
    def from_env(cls) -> "FabricProjectStore":
        return cls(
            os.environ["FABRIC_SQL_SERVER"],
            os.environ["FABRIC_SQL_CATALOG"],
            os.environ.get("FABRIC_SQL_MANAGED_IDENTITY_CLIENT_ID"),
        )

    def list_for_owner(self, owner_id: UUID) -> list[Project]:
        connection = connect_to_fabric_sql(
            self.server, self.catalog, self.managed_identity_client_id
        )
        try:
            cursor = connection.cursor()
            try:
                cursor.execute(
                    """
                    SELECT ProjectId, Title, Description, Status, CreatedAt
                    FROM dbo.VibeForgeProjects
                    WHERE OwnerId = ?
                    ORDER BY UpdatedAt DESC, ProjectId
                    """,
                    (str(owner_id),),
                )
                return [self._project_from_row(row) for row in cursor.fetchall()]
            finally:
                cursor.close()
        finally:
            connection.close()

    def create_for_owner(self, owner_id: UUID, project: ProjectCreate) -> Project:
        project_id = uuid4()
        created_at = datetime.now(UTC)
        connection = connect_to_fabric_sql(
            self.server, self.catalog, self.managed_identity_client_id
        )
        try:
            cursor = connection.cursor()
            try:
                cursor.execute(
                    """
                    INSERT INTO dbo.VibeForgeProjects
                        (ProjectId, OwnerId, Title, Description, Status, CreatedAt, UpdatedAt)
                    VALUES (?, ?, ?, ?, N'Draft', ?, ?)
                    """,
                    (
                        str(project_id),
                        str(owner_id),
                        project.title,
                        project.description,
                        created_at.replace(tzinfo=None),
                        created_at.replace(tzinfo=None),
                    ),
                )
                connection.commit()
            finally:
                cursor.close()
        finally:
            connection.close()
        return Project(
            id=project_id,
            title=project.title,
            description=project.description,
            status="Draft",
            created_at=created_at,
        )

    @staticmethod
    def _project_from_row(row: tuple[object, ...]) -> Project:
        created_at = row[4]
        if not isinstance(created_at, datetime):
            raise TypeError("Fabric SQL returned an invalid project creation timestamp.")
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=UTC)
        return Project(
            id=UUID(str(row[0])),
            title=str(row[1]),
            description=str(row[2]),
            status=str(row[3]),
            created_at=created_at,
        )
