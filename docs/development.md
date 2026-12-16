# Development guide

## Repository conventions

- Keep repository documentation, source, and issue content in English.
- Use the root directories for their documented responsibilities: `portal/`, `platform/`, `infra/`, and `docs/`.
- Keep generated applications in their own repositories; do not add them under this monorepo.
- Treat `OLD/` as historical reference, not as the current specification or a source to copy without review.
- Keep secrets, local environment files, deployment evidence under `.azure/`, archived prototypes under `OLD/`, caches, dependencies, and build output out of version control.
- Do not add a framework, runtime, hosting provider, or identity mechanism before its decision and support requirements are documented.
- Track work in GitHub issues. Give each issue at least one `type:*`, one relevant `area:*`, and one `priority:*` label; add multiple areas when needed. Issue forms assign the type label, but the author or maintainer must add area and priority labels during triage. The form's area selection does not apply a label automatically. Use `phase:functional-validation` for work deferred to the functional validation phase. The project label catalogue is in `.github/labels.yml`; it does not synchronize GitHub labels. Reference the issue in focused commits (for example, `Refs #4`) and record evidence and remaining acceptance criteria on the issue. Close an issue only when its acceptance criteria are met.

## Local Azure CLI context

Use a PowerShell process dedicated to this repository and set `AZURE_CONFIG_DIR` in that process to the ignored `.env.azure-cli-admin` directory at the repository root. On Windows, disable the sign-in broker in that isolated CLI profile before logging in. Confirm that the active account, tenant, and subscription are the intended ones and match `AZURE_TENANT_ID` and `AZURE_SUBSCRIPTION_ID` in the local `.env` before making changes. Do not use or change the machine's default Azure CLI profile for this project.

## Local portal

Install Python 3.12 or 3.13, [uv](https://docs.astral.sh/uv/), and Node.js 22 or 24. Copy `.env.example` to `.env` if needed and configure the tenant, pilot group, and the IDs of the separate API and SPA registrations. Never commit `.env`. The subscription is used for Azure administration, not for authenticating API requests.

If the default Python package index is unreachable, configure `UV_DEFAULT_INDEX` in the current terminal to an approved package mirror. Do not commit credentials in an index URL.

The API registration must expose `api://<API client ID>/access_as_user`, issue version 2 access tokens, and include security group claims. Preauthorize the SPA for that delegated scope. Configure `http://localhost:5173` as a SPA redirect URI. Add each pilot user to the configured security group using an appropriately authorized Entra administrator. No client secret is needed.

The portal's operational drafts and future confirmed-project search data use the existing transactional Fabric SQL Database. Keep project records and any later embedding index in separate tables; only explicitly confirmed, shareable content may be indexed. Use the `SQLDatabase` connection details (`FABRIC_SQL_SERVER` and `FABRIC_SQL_CATALOG`) from that item's settings, not the similarly named SQL analytics endpoint. The app connects with Microsoft Entra authentication; local development uses the repository's isolated Azure CLI profile, and a hosted API will use its own managed identity.

To perform a read-only connectivity check, configure the local SQL Database host and catalog in the root `.env`, then run:

```powershell
Set-Location portal\backend
$env:AZURE_CONFIG_DIR = (Resolve-Path ..\..\.env.azure-cli-admin).Path
uv run python -m vibeforge_api.fabric_sql_smoke
```

The command verifies that the active Azure CLI tenant and subscription match `.env`, connects with `ActiveDirectoryDefault`, and executes only `SELECT 1`. It does not create schema or change data.

Before using project creation, apply `portal/backend/migrations/001_create_vibeforge_projects.sql` once to the configured Fabric SQL Database. It creates the owner-scoped project table and the index used by the private project list; the migration can be safely rerun.

The candidate conversation API uses `portal/backend/migrations/002_create_vibeforge_conversations.sql`
in the same portal database. Until privacy, retention, and access to Fabric's mirrored OneLake
data are agreed, use synthetic content only. The first-reply endpoint is disabled by default.
For local synthetic tests only, set `VIBEFORGE_FOUNDRY_INTAKE_ENABLED=true`,
`FOUNDRY_PROJECT_ENDPOINT`, `FOUNDRY_INTAKE_AGENT_NAME`, `FOUNDRY_INTAKE_AGENT_VERSION`,
and `FOUNDRY_AUTH_MODE=azure-cli`, and use the isolated Azure CLI profile described above.
The backend sends the saved first user message to the specified agent version with
`store: false` and persists a validated response; failures leave the draft intact. The
optional `FOUNDRY_MANAGED_IDENTITY_CLIENT_ID` selects a user-assigned managed identity
when `FOUNDRY_AUTH_MODE=managed-identity`. Real-user access requires a separate privacy and
identity review. To expose the first-turn test interface locally, also set
`VIBEFORGE_SYNTHETIC_INTAKE_UI=true` and restart Vite. Its unsent synthetic idea is kept in
browser session storage, and the most recent 50 saved ideas can be reopened. The interface
stops after the first reply: the similar-app check, later turns, confirmation, and a deletion
policy are not implemented. A response is not an approval.

The [catalog migration](../portal/backend/migrations/003_create_vibeforge_catalog.sql)
is separate from private drafts. Trusted catalog publishers, not employees or the intake
agent, are responsible for supplying reviewed titles and summaries and managing discovery
grants. Only published entries are discoverable: organization-wide within their tenant,
or restricted to the owner and explicitly granted users. Discovery does not grant access to
the underlying application. The future search backend must supply the validated tenant and
user to `dbo.VibeForgeDiscoverableCatalog` before ranking; the function is not a substitute
for API authentication or a permission boundary for direct SQL users. Group grants, the
publisher workflow, embeddings and ranking are not wired yet.
The [opt-in catalog smoke test](../portal/backend/tests/sql/catalog_visibility.sql) requires the
migration and an authorized SQL connection. Run it with `sqlcmd -b -i` against the
transactional portal database using the isolated Entra CLI profile. It uses only synthetic
entries and rolls back its transaction.

In separate PowerShell terminals:

```powershell
Set-Location portal\backend
uv sync
uv run uvicorn vibeforge_api.main:create_configured_app --factory --host 127.0.0.1 --port 8000
```

```powershell
Set-Location portal\frontend
npm ci
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` to the local API; the API does not expose a cross-origin browser endpoint. The build embeds only the three public Entra identifiers read from the root `.env`, not the rest of that file. Restart Vite after changing them.

Pilot authorization is evaluated by the API from the signed access token. A missing group claim or Entra group-overage indication is denied rather than inferred from the browser; group membership changes may take effect only after a new access token is issued. This setup is for local development, not a production deployment.

## Change workflow

1. Open an issue using the relevant feature, bug, technical task, or decision form.
2. Make focused commits that reference the issue. During the pilot, publish directly to `main` when authorized; a pull request is not required for this repository's current workflow. This does not change independent checks for generated application repositories.
3. Describe scope, observable acceptance criteria, risks, and the checks performed.
4. Update directly related documentation and decision records.
5. Require the appropriate owner review for platform, security, profile, and deployment-policy changes.

## Validation expectations

Choose checks that prove the behavior introduced by the change. For implementation work, use the repository's selected formatter, linter, type checker, tests, and build once those tools have been chosen and documented. Do not report a check as successful if it did not run or if it validated only a proxy for the requirement.

For the initial portal, run `uv run pytest` and `uv run ruff check .` from `portal\backend`, and `npm run build` from `portal\frontend`. Browser-based verification of real sign-in also requires an authorized pilot user and an unauthorized user.

Project CI runs on `main` pushes, pull requests, and manual dispatch. It checks the portal with Python 3.13 and Node.js 24 and validates the checked-in starter against its profile. GitHub-hosted runners use public PyPI and npm; local policy may still require an approved package mirror. The frontend build uses synthetic Entra identifiers. CI does not access Azure or deploy, and a post-push result is not a pre-merge gate.

## Decisions

Record decisions that constrain future work in `docs/decisions/`. Include the context, options considered, chosen direction, consequences, and status. Supersede a decision with a new record rather than silently changing the historical rationale.
