import json
import os
import shutil
import subprocess
from pathlib import Path

from dotenv import load_dotenv

from vibeforge_api.fabric_sql import connect_to_fabric_sql


def verify_isolated_azure_context(repository_root: Path) -> None:
    expected_profile = repository_root / ".env.azure-cli-admin"
    configured_profile = os.environ.get("AZURE_CONFIG_DIR")
    if not configured_profile or os.path.normcase(
        str(Path(configured_profile).resolve())
    ) != os.path.normcase(str(expected_profile.resolve())):
        raise RuntimeError(
            "Set AZURE_CONFIG_DIR to the repository's .env.azure-cli-admin "
            "profile before running this smoke test."
        )

    azure_cli = shutil.which("az.cmd" if os.name == "nt" else "az")
    if azure_cli is None:
        raise RuntimeError("Azure CLI was not found on PATH.")
    command = [
        azure_cli,
        "account",
        "show",
        "--only-show-errors",
        "-o",
        "json",
    ]
    try:
        result = subprocess.run(
            subprocess.list2cmdline(command) if os.name == "nt" else command,
            shell=os.name == "nt",
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError) as error:
        raise RuntimeError("Unable to verify the isolated Azure CLI account.") from error

    account = json.loads(result.stdout)
    if (
        account.get("tenantId") != os.environ["AZURE_TENANT_ID"]
        or account.get("id") != os.environ["AZURE_SUBSCRIPTION_ID"]
    ):
        raise RuntimeError(
            "The isolated Azure CLI account does not match the repository configuration."
        )


def run_smoke_test() -> None:
    repository_root = Path(__file__).resolve().parents[3]
    load_dotenv(repository_root / ".env")
    verify_isolated_azure_context(repository_root)

    connection = connect_to_fabric_sql(
        os.environ["FABRIC_SQL_SERVER"],
        os.environ["FABRIC_SQL_CATALOG"],
    )
    try:
        cursor = connection.cursor()
        try:
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            if result is None or result[0] != 1:
                raise RuntimeError("Fabric SQL returned an unexpected smoke-test result.")
        finally:
            cursor.close()
    finally:
        connection.close()


if __name__ == "__main__":
    run_smoke_test()
    print("Fabric SQL connection verified with SELECT 1; no data was changed.")
