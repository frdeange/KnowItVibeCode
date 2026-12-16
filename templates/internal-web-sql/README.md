# Internal web application starter with Fabric SQL

`internal-web-sql@1` is the candidate for apps that need server-side logic and shared persistence. It uses the same React/FastAPI baseline as `internal-web@1` and adds the `fabric-sql-schema@1` data profile. The infrastructure belongs to the platform: one shared Fabric SQL database per environment, and a separate schema and application identity for each app. The portal database is not a target.

## Run and check locally

Use the versions in `.python-version` and `.node-version`, plus `uv 0.11.17`. The SQL driver needs native C++ and Kerberos libraries on Linux; the container installs them for Alpine:

```text
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked pytest
npm --prefix frontend ci --engine-strict
npm --prefix frontend run lint
npm --prefix frontend test
npm --prefix frontend run build
podman build --tag internal-web-sql:local .
podman run --rm --publish 127.0.0.1:8000:8000 internal-web-sql:local
```

The starter page and `/api/health` check the API process, not database connectivity. The automated unit tests do not contact Fabric.

## Bind and verify storage

The platform supplies the transactional SQL hostname (`FABRIC_SQL_SERVER`), database (`FABRIC_SQL_CATALOG`), and schema (`FABRIC_SQL_SCHEMA`, `app_` plus the platform UUID as 32 lowercase hex digits). Use the app's managed identity; supply `FABRIC_SQL_MANAGED_IDENTITY_CLIENT_ID` only for a user-assigned identity. No connection secrets belong in the repository or frontend. The frontend has no direct SQL access.

Before deploying, a platform-controlled migration identity must create the schema and apply `migrations/001_starter_probe.sql` with the validated schema as `AppSchema`. The runtime identity needs item `Read` in Fabric to connect, plus SQL permissions scoped to the app's schema. It does not own the schema and cannot create or drop its objects. Do not grant workspace-level roles, broad database roles, or OneLake data access to the app.

In the deployed workload container, `/app/.venv/bin/python -m backend.fabric_sql` verifies its identity can insert and read a synthetic row in the assigned schema, then rolls back the transaction. It fails on missing settings, authorization, schema, or database errors; it never falls back to local storage. This command is not exposed as an HTTP endpoint. Application features can use the same configuration to read and write their own tables.

Do not treat template validation as approval to provision infrastructure. Preview bindings must use synthetic data and separate preview resources; integration testing must verify cross-app denial and cleanup before use.
