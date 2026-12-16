# KnowIt Build Studio portal

This directory contains Build Studio's authoring frontend and API. It is not a starter for generated applications; those live in the central platform repository and build independently of the portal. The portal's primary workflow is a multi-turn challenge conversation with a versioned Microsoft Foundry Prompt Agent. The agent asks clarifying questions and returns a proposed brief, with no tools or access to organizational data. The portal does not create projects, search the organization, save conversations, enforce employee quotas or start builds or deployments.

## Provision the challenge intake agent

The authenticated portal uses a persisted Prompt Agent in the dedicated USPO Foundry project. Its definition and structured brief schema are kept in `knowit_portal/scoping.py`; it has no tools and cannot create repositories or access the generated-app environment. Foundry authentication uses Microsoft Entra only.

For a one-time create or an intentional version update, configure these variables in the backend shell:

| Variable | Value |
|---|---|
| `FOUNDRY_PROJECT_ENDPOINT` | USPO project endpoint, mapped from `FOUNDRY_USPO_PROJECT_ENDPOINT` in the local `.env` |
| `FOUNDRY_MODEL` | USPO model deployment name, mapped from `FOUNDRY_USPO_DEPLOYMENT_NAME` |
| `FOUNDRY_SUBSCRIPTION_ID` | The explicit Azure subscription GUID |
| `FOUNDRY_AGENT_NAME` | `knowit-challenge-intake` |

From this directory, run `python -m knowit_portal.provision_foundry_agent` using the Azure CLI identity. It creates the agent only if the name is unused; it never silently overwrites an existing agent. To publish an intentional instruction change as a new immutable version, pass `--update`. The CLI identity needs permission to create agent versions in the selected project.

## Run a live local conversation

The local chat harness prefers the Prompt Agent when `FOUNDRY_AGENT_NAME` is configured. It sends the current transcript to the agent's Responses endpoint with storage disabled. For the legacy direct-model experiment only, it can instead use an Azure Foundry Azure OpenAI deployment that supports Chat Completions, structured outputs and `reasoning_effort: minimal`. Configure the relevant environment variables in the backend shell:

| Variable | Value |
|---|---|
| `FOUNDRY_SUBSCRIPTION_ID` | Subscription GUID used for the local Azure CLI identity |
| `FOUNDRY_PROJECT_ENDPOINT` | Foundry project endpoint used with `FOUNDRY_AGENT_NAME` |
| `FOUNDRY_AGENT_NAME` | Prompt Agent name, `knowit-challenge-intake` |
| `FOUNDRY_ENDPOINT` | Legacy Foundry account HTTPS root URL, without `/openai` or a project path |
| `FOUNDRY_MODEL` | Model deployment name (legacy direct-model path or agent provisioning) |
| `KNOWIT_LOCAL_CHAT_CODE` | Fresh random code generated locally (at least 32 characters). Never commit it, put it in a URL, or share it outside the test. |

Foundry authentication is Microsoft Entra only: Azure CLI for the local harness, managed identity in Azure. For the legacy direct-model path, use the account root of the OpenAI endpoint and its matching deployment name. The portal reads its process environment; it does not load a repository-root `.env` automatically.

With the Python environment installed as described below, start the **separate local-only** backend from `apps/portal`:

```powershell
.\.venv\Scripts\python.exe -m uvicorn knowit_portal.chat_api:local_chat_from_environment --factory --host 127.0.0.1 --port 8001 --no-proxy-headers
```

In another shell run `npm ci` and `npm run dev:chat` from `apps/portal/frontend`, then open [the live local chat](http://127.0.0.1:4176/) and enter the local code. Use fictional data only. This mode really calls Azure Foundry using the scoped Azure CLI identity. It is not an Entra sign-in. Do not bind it to a network interface, put it behind an external proxy, or deploy it. Normal employee traffic must use the authenticated portal.

When the agent proposes a brief, select **Prepare public brief**. Edit the title, goal and two to five criteria separately from the chat. The preview shows those exact fields and identifies the intended destination as a public GitHub issue. Confirming only marks that draft as reviewed in the current page; it saves and publishes nothing. Editing the draft or completing another chat turn requires a new preview and confirmation. A later agent proposal does not overwrite your edits.

## Run the earlier offline workflow prototype

From `apps/portal/frontend`, with Node.js 24.23.0, npm 11.21.3, and npm configured to use the approved corporate package proxy:

```powershell
npm ci
npm run dev:demo
```

Open [Build Studio](http://127.0.0.1:4173/). Select **Interactive 3D cube** to try the new-app path, or **Equipment checkout** to try the reuse or exception path. Reopen saved challenges under **My projects**. Only use sample data: demo records stay in local storage on this browser and origin. They are not tied to an employee account. Clear the origin's site data to reset the demo.

There is no Entra, GitHub, Azure, quota, or AI activity in this mode. The draft task list does not create GitHub issues. Reuse and review decisions do not create access requests or notify reviewers. Preview and publication are shown as unavailable. Never deploy a `build:demo` output as the authenticated portal.

Frontend checks: `npm run lint`, `npm test`, `npm run build`, and `npm run build:demo`.

## Entra configuration

The default frontend build requires Entra and does not fall back to demo mode. After sign-in it calls `GET /api/me` before showing an authorized session. `POST /api/challenge/chat` requires `Creator` or `PlatformOwner`. Configure `FOUNDRY_PROJECT_ENDPOINT` and `FOUNDRY_AGENT_NAME` for the backend and grant its managed identity access to the agent. Optionally select a user-assigned identity with `FOUNDRY_MANAGED_IDENTITY_CLIENT_ID`. If the service is not configured or cannot return a usable reply, the API reports an error without synthesizing a brief. Authenticated history, quotas, catalog persistence, and delivery are not connected yet. The initial Fabric SQL catalog schema exists but remains unused by the API; do not expose this pilot path to general employees without those controls.

Use two single-tenant app registrations in the authorized pilot directory:

1. Register the **portal API** and set its requested access token version to `2`. Use `api://<api-client-guid>` as the Application ID URI and expose the delegated `access_as_user` scope. Define the `Creator`, `Reviewer`, and `PlatformOwner` app role values for users and assign those roles to authorized pilot users or groups.
2. Register the **browser portal** as a separate SPA client. Grant it delegated permission to the API's `access_as_user` scope and use authorization code flow with PKCE. For local testing, register the exact loopback SPA redirect `http://127.0.0.1:4173/redirect.html` and the post-logout return URI `http://127.0.0.1:4173/`. Entra may require adding HTTP loopback redirects for `127.0.0.1` through the app registration manifest. Serve the redirect bridge without a `Cross-Origin-Opener-Policy` header.
3. Configure the API with the tenant GUID, the API's application (client) GUID, and the SPA's application (client) GUID. No client secret is needed by this verifier. In Azure, configure `FOUNDRY_PROJECT_ENDPOINT`, `FOUNDRY_AGENT_NAME`, and `FOUNDRY_MANAGED_IDENTITY_CLIENT_ID` as applicable. Grant the portal's managed identity `Foundry Agent Consumer` at the agent or project scope. The Foundry project's own managed identity needs `Foundry User` on the account for model access; verify that assignment if agent inference fails. No role assignments are changed by the provisioning script. The authenticated portal fails closed with `503` if the Prompt Agent is not configured; it does not switch to the legacy direct-model path.
4. Copy `frontend/.env.example` to `frontend/.env.local` and set the matching `VITE_ENTRA_TENANT_ID`, `VITE_ENTRA_API_CLIENT_ID`, and `VITE_ENTRA_PORTAL_CLIENT_ID`. These are public client identifiers, not credentials. Run `npm run dev` from `apps/portal/frontend`. Vite proxies `/api` to the loopback identity API on port `8001`. A deployed portal must serve `redirect.html` and route `/api` to the identity API on the same HTTPS origin.

The client sends its **API access token**, not an ID token, as `Authorization: Bearer …`. The API validates the signature using the tenant's signing keys and requires the expected issuer, audience, tenant, SPA client, scope and at least one approved role. It identifies the employee by `(tenant_id, object_id)`, not by name or email. Missing or invalid tokens receive `401`, valid but unauthorized tokens receive `403`, and signing-key lookup failures receive `503`.

## Run and verify the identity API locally

From this directory, using the Python version in `.python-version` and pip configured to use the approved package proxy:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements.lock
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m mypy --strict knowit_portal tests
.\.venv\Scripts\python.exe -m pytest
```

The tests use locally generated signing keys and require no Azure credentials. To run against a real test registration:

```powershell
$env:AZURE_TENANT_ID = '<tenant-guid>'
$env:ENTRA_API_CLIENT_ID = '<api-client-guid>'
$env:ENTRA_PORTAL_CLIENT_ID = '<spa-client-guid>'
.\.venv\Scripts\python.exe -m uvicorn knowit_portal.api:app_from_environment --factory --host 127.0.0.1 --port 8001
```

The dependency lock includes the development group. When updating it, resolve `pyproject.toml` and the `dev` group together against the approved package mirror using `uv pip compile --universal --generate-hashes`. Keep only SHA-256 hashes, and do not record mirror URLs or credentials in the lock.
