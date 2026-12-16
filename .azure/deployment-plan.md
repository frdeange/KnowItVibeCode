# Azure Deployment Plan

> **Status:** Validated

## 1. Project overview

Deploy the existing VibeForge pilot portal to Azure Container Apps.

## 2. Requirements and Azure context

- Classification: pilot, not production.
- Scale and budget: small, consumption-oriented pilot; Azure usage and logging
  can incur costs and scale-to-zero does not guarantee zero cost.
- Subscription: ME-MngEnvMCAP641954-frdeange-1 (`12179b5c-5de8-4da8-b80e-614ba5305ae8`)
- Resource group: `RG-VibeForge`
- Region: `spaincentral` (Container Apps); existing registry in `swedencentral`
- Existing container registry: `vibeforgeportalacr`
- User-selected environment: `vibeforge-aca-env` in `RG-VibeForge`, confirmed
  after Azure scheduled the former environment in `Default-ActivityLogAlerts`
  for deletion. No environment or demo app is managed by this deployment.

## 3. Components and deployment method

| Component | Current technology | Target |
|---|---|---|
| Portal frontend | React, TypeScript, Vite | Public HTTPS Container App |
| Portal API | Python, FastAPI | Internal-ingress Container App |
| Application storage | Existing Fabric SQL Database | Reuse existing database |

Use Bicep in `infra/` and Azure CLI with the repository-isolated Azure profile.
The deployment uses the existing registry and Container Apps environment.
No local Docker executable is available; evaluate ACR Tasks for building images
without sending `.env`, credentials, local caches, or unrelated files as build
context. ACR Tasks may be unavailable for free credits; fail explicitly if so.

## 4. Architecture and security

- Deploy two consumption Container Apps into the existing environment without
  creating or updating the environment itself.
- Serve the SPA through HTTPS and proxy same-origin `/api` requests to the
  backend's internal endpoint. The current Vite development proxy is not a
  production proxy.
- Preserve Entra pilot-group authorization and add the deployed SPA redirect
  URI without removing the localhost URI.
- Use managed identities for pulling private images and give only the backend
  identity access to the Fabric SQL Database. Grant only the item and table
  permissions necessary for this application; verify Fabric tenant
  service-principal settings. Do not enable ACR admin credentials.
- Leave the environment's Azure Monitor configuration unchanged.
- Scope the ABAC-enabled registry's Repository Reader assignment for each
  managed identity to its own image repository.
- Internal ingress is reachable by other workloads in the environment; it is
  not an isolation boundary. Future untrusted preview apps require a separate
  security design before they share this environment.
- Confirm Entra sign-in, anonymous denial, draft persistence and owner
  isolation after deployment, and report any manual verification required.

## 5. Provisioning limits and prerequisites

| Resource | Current / requested | Evidence |
|---|---|---|
| Managed environments | Reuse 1; create 0 | Spain Central resource reported `Succeeded` by Azure on 2026-12-15; Consumption profile available |
| Container Apps | 2 in the existing environment | Verify capacity after a healthy environment is available |
| Managed identity | Needed for private registry pulls and backend database access | Verify role-assignment permissions and propagation during validation |
| ACR | Existing registry reused | Confirmed in the application resource group; ABAC repository permissions enabled |

`az quota usage show` returned `MissingRegistrationForResourceProvider` even
after `Microsoft.Quota` was registered. The managed-environment count above is
an ARM resource-list fallback, not an official quota-usage response; regional
capacity and environment-specific quotas are not guaranteed by this count.
Both `Microsoft.App` and `Microsoft.Quota` are now registered, with explicit
user authorization.

Do not use the former Sweden Central environment `vibeforge-acaenv`: it failed
to provision due to `ManagedEnvironmentCapacityHeavyUsageError`. The local
environment name must match the verified target before reusing it for deployment.

## 6. Execution and validation checklist

- [x] Confirm subscription, resource group and region with user.
- [x] Check existing resource inventory and managed-environment limit.
- [x] User approved preparation with the proposed deployment approach.
- [x] Prepare container definitions, production routing, IaC, and documentation.
- [x] Verify image build contexts, tests, frontend build, IaC and Azure what-if.
- [x] Invoke Azure validation and complete its validation proof.
- [x] All validation checks pass.
  - [x] Core validation: CLI, authentication, build, ARM validate and what-if.
  - [x] Azure Policy validation.
  - [x] Node.js runtime and identity checks.
- [x] Deploy through the Azure deployment workflow after validation.
- [x] Grant item-level Read on the Fabric SQL Database to the backend identity.
- [x] Verify HTTPS, sign-in, API authorization and real draft persistence.

## 7. Validation proof

Validation on 2026-12-15:

- The Bicep validation helper ran `az bicep build`, `az deployment group
  validate` and `az deployment group what-if` for both phases against
  `RG-VibeForge`. Both returned PASS with no modifications or deletions.
  The app preview used placeholder tag strings; this does not verify image pulls.
- The inherited policy query reported no assignments. The environment usage API
  returned 0 of 500 Consumption cores in use.
- `npm run build`, 26 Python tests and `ruff check .` passed. The frontend image
  builds on Node.js 24 LTS (supported by `package.json`) and serves static assets
  with Nginx; there is no Node.js runtime in the deployed container. The local
  build was run on the workstation's Node, not the container image.
- Static RBAC review confirmed separate repository-scoped Reader assignments
  for frontend and API. The backend's database principal and table grants were
  verified against the live Fabric SQL Database on 2026-12-16.
- Local SPA returned HTTP 200 and the local anonymous API returned HTTP 401.

## 8. Hosted deployment and verification

- ACR runs `dt3` and `dt4` published the initial Linux images; the temporary
  publishing assignment was removed. Both managed identities have verified
  repository-scoped Reader assignments.
- ARM validation and what-if against the confirmed `RG-VibeForge` environment
  showed exactly two Container App creations. Both apps deployed by digest
  and reached ready revisions. No environment changes were part of the rollout.
- [Portal HTTPS URL](https://vibeforge-portal.salmonwater-c5b07d1c.spaincentral.azurecontainerapps.io)
  returned 200. Its Entra SPA redirect was added and verified without removing
  either local URI. The backend has internal ingress; a direct external
  request returned 404.
- The hosted proxy initially returned 502. Nginx logged an upstream
  certificate verification failure. OpenSSL rejected the endpoint chain
  at depth 1 and verified the hostname and chain at depth 2. Build `dt5`
  fixed that failure; Azure ingress then returned 426 until the proxy
  was configured to use HTTP/1.1 upstream.
- Frontend build `dt6` (`sha256:f8ec04ab5fd3c2cdce06cfbed43488667dd3b61e98f421d28f3e582826964ba3`)
  is healthy at 100% traffic. The portal returned 200; anonymous requests
  to `/api/me` and `/api/projects` both returned 401 through the proxy.
  Upstream TLS verification is still enabled. The temporary, repository-scoped
  ACR publishing role was removed.
- Fabric SQL contains the backend identity's database user with only the
  explicit object grants `SELECT` and `INSERT` on `dbo.VibeForgeProjects`
  and no explicit database role membership. An authorized user granted the
  backend identity item-level Read via Fabric's item UI; no public grant API
  was found. The administrator-only tenant-settings query returned
  `InsufficientScopes`, so the setting was not inspected directly. Successful
  SQL reads and writes through the deployed managed identity after item sharing
  functionally verified that the required service-principal setting is enabled
  for this application. No workspace-wide role or tenant-wide setting changed.
- On 2026-12-16, an authenticated pilot user opened the hosted portal,
  created a uniquely named temporary draft, and saw it again after reloading.
  This verified Entra sign-in, group authorization, managed-identity
  connectivity to Fabric SQL, and end-to-end insert/list persistence. The
  exact temporary test row was deleted afterward and a SQL readback confirmed
  no matching test draft remains. A hosted cross-user isolation test was not
  performed; the API derives `OwnerId` from the validated token and scopes
  reads to that identifier.
