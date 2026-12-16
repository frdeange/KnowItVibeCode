from unittest.mock import patch
from uuid import UUID

import pytest

from backend.fabric_sql import FabricSql, verify_storage

HOST = "test.database.fabric.microsoft.com"
SCHEMA = "app_00112233445566778899aabbccddeeff"


def test_rejects_an_unscoped_or_invalid_schema() -> None:
    with pytest.raises(ValueError, match="FABRIC_SQL_SCHEMA"):
        FabricSql(HOST, "test_db", "dbo")
    with pytest.raises(ValueError, match="FABRIC_SQL_SCHEMA"):
        FabricSql(HOST, "test_db", f"{SCHEMA}];--")


def test_connection_uses_managed_identity_and_certificate_validation() -> None:
    client_id = UUID("00112233-4455-6677-8899-aabbccddeeff")
    settings = FabricSql(HOST, "test_db", SCHEMA, client_id)
    expected_auth = f"Authentication=ActiveDirectoryMSI;UID={client_id};"
    assert expected_auth in settings.connection_string
    assert "Encrypt=yes;TrustServerCertificate=no;" in settings.connection_string
    assert "UID=" not in FabricSql(HOST, "test_db", SCHEMA).connection_string


@pytest.mark.parametrize("found", [True, False])
def test_probe_is_schema_scoped_and_rolls_back(found: bool) -> None:
    settings = FabricSql(HOST, "test_db", SCHEMA)
    probe = UUID("11223344-5566-7788-99aa-bbccddeeff00")
    with (
        patch("backend.fabric_sql.connect") as connect,
        patch("backend.fabric_sql.uuid4", return_value=probe),
    ):
        connection = connect.return_value.__enter__.return_value
        cursor = connection.cursor.return_value.__enter__.return_value
        cursor.fetchone.return_value = (probe,) if found else None
        if found:
            verify_storage(settings)
        else:
            with pytest.raises(RuntimeError, match="did not read back"):
                verify_storage(settings)

        assert cursor.execute.call_count == 2
        insert, select = cursor.execute.call_args_list
        assert insert.args == (
            f"INSERT INTO [{SCHEMA}].[starter_probe] (probe_id) VALUES (?)",
            str(probe),
        )
        assert select.args == (
            f"SELECT probe_id FROM [{SCHEMA}].[starter_probe] WHERE probe_id = ?",
            str(probe),
        )
        connection.rollback.assert_called_once_with()
