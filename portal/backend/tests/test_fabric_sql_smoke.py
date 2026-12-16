from pathlib import Path

import pytest

from vibeforge_api.fabric_sql import build_connection_string
from vibeforge_api.fabric_sql_smoke import verify_isolated_azure_context


def test_builds_encrypted_fabric_sql_database_connection() -> None:
    connection_string = build_connection_string(
        "tcp:server.database.fabric.microsoft.com,1433",
        "VibeForge-sql-123",
    )

    assert "Server=tcp:server.database.fabric.microsoft.com,1433;" in connection_string
    assert "Database=VibeForge-sql-123;" in connection_string
    assert "Authentication=ActiveDirectoryDefault;" in connection_string
    assert "Encrypt=yes;" in connection_string
    assert "TrustServerCertificate=no;" in connection_string


def test_builds_connection_with_explicit_managed_identity() -> None:
    client_id = "00000000-0000-0000-0000-000000000123"
    connection_string = build_connection_string(
        "server.database.fabric.microsoft.com", "catalog", client_id
    )

    assert f"Authentication=ActiveDirectoryMSI;UID={client_id};" in connection_string
    assert "ActiveDirectoryDefault" not in connection_string
    with pytest.raises(ValueError):
        build_connection_string("server.database.fabric.microsoft.com", "catalog", "invalid;UID=x")


@pytest.mark.parametrize(
    ("server", "catalog"),
    [
        ("server.fabric.microsoft.com", "VibeForge-sql"),
        (
            "server.database.fabric.microsoft.com;Authentication=SqlPassword",
            "VibeForge-sql",
        ),
        ("server.database.fabric.microsoft.com", "VibeForge-sql;Encrypt=no"),
        ("server.database.fabric.microsoft.com", ""),
    ],
)
def test_rejects_non_database_endpoint_and_connection_string_injection(
    server: str, catalog: str
) -> None:
    with pytest.raises(ValueError):
        build_connection_string(server, catalog)


def test_requires_the_repository_local_azure_cli_profile(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("AZURE_CONFIG_DIR", raising=False)

    with pytest.raises(RuntimeError, match="AZURE_CONFIG_DIR"):
        verify_isolated_azure_context(tmp_path)
