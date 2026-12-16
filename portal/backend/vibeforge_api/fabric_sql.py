from uuid import UUID

from mssql_python import connect


def build_connection_string(
    server: str, catalog: str, managed_identity_client_id: str | None = None
) -> str:
    host = server.removeprefix("tcp:").split(",", 1)[0].strip()
    if not host.endswith(".database.fabric.microsoft.com") or any(
        character in host for character in ";{}\r\n"
    ):
        raise ValueError("FABRIC_SQL_SERVER must identify a Fabric SQL Database host.")
    if not catalog or any(character in catalog for character in ";{}\r\n"):
        raise ValueError("FABRIC_SQL_CATALOG must be a valid database name.")
    authentication = "Authentication=ActiveDirectoryDefault;"
    if managed_identity_client_id:
        client_id = UUID(managed_identity_client_id)
        authentication = f"Authentication=ActiveDirectoryMSI;UID={client_id};"
    return (
        f"Server=tcp:{host},1433;Database={catalog};"
        f"{authentication}Encrypt=yes;"
        "TrustServerCertificate=no;"
    )


def connect_to_fabric_sql(
    server: str, catalog: str, managed_identity_client_id: str | None = None
):
    return connect(
        build_connection_string(server, catalog, managed_identity_client_id), timeout=15
    )
