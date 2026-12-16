import os
import re
from dataclasses import dataclass
from uuid import UUID, uuid4

from mssql_python import connect


@dataclass(frozen=True)
class FabricSql:
    host: str
    database: str
    schema: str
    identity_client_id: UUID | None = None

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[a-z0-9-]+\.database\.fabric\.microsoft\.com", self.host):
            raise ValueError("FABRIC_SQL_SERVER must be a Fabric SQL hostname.")
        if not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_ -]{0,127}", self.database):
            raise ValueError("FABRIC_SQL_CATALOG must be a valid database name.")
        if not re.fullmatch(r"app_[0-9a-f]{32}", self.schema):
            raise ValueError("FABRIC_SQL_SCHEMA must match app_<uuid_hex>.")

    @classmethod
    def from_environment(cls) -> "FabricSql":
        client_id = os.environ.get("FABRIC_SQL_MANAGED_IDENTITY_CLIENT_ID")
        return cls(
            os.environ["FABRIC_SQL_SERVER"],
            os.environ["FABRIC_SQL_CATALOG"],
            os.environ["FABRIC_SQL_SCHEMA"],
            UUID(client_id) if client_id else None,
        )

    @property
    def connection_string(self) -> str:
        identity = f"UID={self.identity_client_id};" if self.identity_client_id else ""
        return (
            f"Server=tcp:{self.host},1433;Database={{{self.database}}};"
            f"Authentication=ActiveDirectoryMSI;{identity}"
            "Encrypt=yes;TrustServerCertificate=no;"
        )


def verify_storage(settings: FabricSql) -> None:
    table = f"[{settings.schema}].[starter_probe]"
    probe_id = str(uuid4())
    connection_string = settings.connection_string
    with connect(connection_string, timeout=15, autocommit=False) as connection:
        try:
            with connection.cursor() as cursor:
                cursor.execute(f"INSERT INTO {table} (probe_id) VALUES (?)", probe_id)
                read_probe = f"SELECT probe_id FROM {table} WHERE probe_id = ?"
                cursor.execute(read_probe, probe_id)
                record = cursor.fetchone()
                if record is None or str(record[0]).lower() != probe_id:
                    raise RuntimeError("SQL probe did not read back its row.")
        finally:
            connection.rollback()


if __name__ == "__main__":
    verify_storage(FabricSql.from_environment())
    print("Fabric SQL schema read/write probe passed; the write was rolled back.")
