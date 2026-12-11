# Azure infrastructure and shared-resource contract

## Scope and actual state

The pilot targets an authorized non-production Azure subscription and Entra tenant. Keep the actual tenant, subscription, resource names and endpoints in authorized deployment configuration outside this public repository. Always explicitly select the subscription for management operations; do not rely on the Azure CLI default. This is a non-production partner demo, not approval for production deployment.

| Item | Evidence / status | Decision |
|---|---|---|
| Azure subscription / tenant | User supplied; management access verified. | Target for pilot only. |
| Foundry test account and GPT-5 deployment | A synthetic local multi-turn scope conversation returned a live answer from an existing test deployment. | **Candidate only.** Confirm owner, permitted usage, capacity, networking, data processing and model lifecycle before treating it as shared pilot infrastructure. Do not recreate or modify it implicitly. |
| Entra portal/API | Identity verification code exists; the two app registrations, role assignments and interactive test remain outstanding. | Directory administrator to create/authorize; ownership and lifecycle to be agreed. |
| Other platform resources below | No project-specific deployment or end-to-end readiness has been demonstrated. | Proposed; inventory candidate shared services before creating anything. “Not verified” is not “absent.” |

This is a **draft design/inventory**, not a deployment-ready, WAF-verified infrastructure plan. Region, SKU, network topology, budget, retention, resilience, data residency and reuse permissions require platform-owner review. No resources are created or changed by this document.

## Resource inventory and ownership

| Component | Intended resource / scope | Sharing / purpose | Status and prerequisite |
|---|---|---|---|
| Resource groups and tags | `Microsoft.Resources/resourceGroups` | Separate platform, untrusted preview and corporate-demo ownership/lifecycle; choose actual boundaries with the subscription owner. | New or existing: decide names, tags, budget and permissions. |
| Portal runtime | `Microsoft.App/managedEnvironments` + `Microsoft.App/containerApps` | Shared portal API/frontend, separate from workers and generated apps. | Not provisioned for this project; configure HTTPS, network ingress, scaling and health. |
| Development worker | `Microsoft.App/jobs` or other isolated execution pool | Per-job isolated workspace and narrowly scoped temporary GitHub access. | Technology and untrusted-code isolation still require a spike; do not assume a Container Apps Job alone is a sufficient sandbox. |
| Preview runtime | Separate Container Apps environment/apps or equivalent verified isolation | Per-app short-lived preview, 24-hour TTL, authenticated access, quota and cleanup; no production data. | Not provisioned; confirm egress, isolation, cost caps and cleanup. |
| Corporate demo target | Separate Container Apps environment/app | Dedicated promotion target for approved artifacts; not production. | Not provisioned; publisher-only identity and independent approval required. |
| Container registry | `Microsoft.ContainerRegistry/registries` | Shared approved build artifacts; retain digest, scan evidence and immutable promotion reference. | Candidate shared registry or new; verify private access, retention, pull permissions and scanning. |
| Foundry | Existing or approved `Microsoft.CognitiveServices/accounts` and model deployments | Scope and development model access; Azure RBAC and separately tracked usage. | Existing test resource is only a candidate, not an approved shared contract. |
| Relational data | `Microsoft.DBforPostgreSQL/flexibleServers`, PostgreSQL 17 | Portal-owned history, decisions, quota reservations, catalog and audit. | Proposed; validate Entra auth, network, backup/restore, pgvector support and retention. Per-generated-app data must not share portal credentials. |
| Queue | `Microsoft.ServiceBus/namespaces` / queue, or approved equivalent | Bounded, durable dispatch; at-least-once delivery with idempotent consumers. | Proposed; assess quota, delivery, dead-letter and worker identity. |
| Configuration | `Microsoft.AppConfiguration/configurationStores`, or a platform-owned versioned binding registry | Non-secret, environment-specific shared resource identifiers and bindings. | Optional shared service; choose owner and entitlement model before implementation. |
| Secrets | `Microsoft.KeyVault/vaults` | Store only unavoidable secrets/certificates, scoped by environment and trust boundary. | Candidate existing or new; enable RBAC, auditing, network controls, soft delete and purge protection per policy. |
| Identity | `Microsoft.ManagedIdentity/userAssignedIdentities` and Entra app registrations | Separate portal, worker, preview and publisher identities; workload federation where supported. | Not configured; define least-privilege role assignments and owners. |
| Telemetry | `Microsoft.OperationalInsights/workspaces` + `Microsoft.Insights/components` | Logs, metrics, tracing, audit correlation and alerts, with redaction and retention. | Candidate shared or new; no prompt/secret payload logging by default. |
| Network / DNS | VNets, subnets, private endpoints, private DNS and egress controls where approved | Isolate data/registry/secret endpoints; provide authenticated ingress. | Topology, firewall, DNS, access from Actions and cost must be validated together. |
| Scheduled cleanup | Container Apps Job or approved scheduler | Enforce preview expiry and reconcile orphan resources. | Not implemented; verify behavior when deletion fails or a worker crashes. |

Entra app registrations and GitHub organization/app/rulesets are dependencies but are not Azure resource-group resources. A GitHub App and GitHub Actions OIDC federation require separate GitHub-side administration.

## Azure delivery from a public GitHub repository

The public platform repository can host the deployment workflow, but does not grant Azure permissions or replace an authorized organization for private generated repositories and independent checks.

- Use [GitHub Actions OIDC federation to Azure](https://docs.github.com/actions/how-tos/security-for-github-actions/security-hardening-your-deployments/configuring-openid-connect-in-azure), not a stored Azure client secret. Scope the Entra federation to the exact repository and a protected deployment environment. Require deployment from the protected branch and independent approval where supported; verify that fork PRs and ordinary CI cannot assume the deployment identity.
- Grant `id-token: write` only to the trusted deployment job. Grant its Azure identity only the roles needed in the approved pilot scope. Keep environment-specific identifiers in GitHub Environment configuration and use workload managed identities for runtime access.
- Do not deploy from PR events or run untrusted generated code in a job that can authenticate to Azure. Avoid printing internal infrastructure values or user data to public Actions logs and artifacts.
- These are prerequisites for configuring deployment; the repository does not yet have an authorized federation or deployment workflow.

## How shared resources are discovered and consumed

**Key Vault is for secrets, not the entire resource catalog.** Proposed flow:

1. A platform owner registers each approved binding in a versioned, access-controlled configuration store (Azure App Configuration if adopted; otherwise a platform-owned equivalent). Record environment, resource type and Azure resource ID, non-secret endpoint, authentication method, owner, allowed workload/profile, version and lifecycle. Validate bindings against policy at provisioning time.
2. Non-secret identifiers/endpoints can be injected by trusted deployment configuration. They are not credentials; do not put access tokens, private keys or connection strings in source control, issues, logs, browser bundles or deployment outputs.
3. Prefer a workload's **own managed identity and least-privilege RBAC** to authenticate directly to Foundry, ACR, PostgreSQL, Service Bus and other supported resources. Do not distribute a shared master credential to generated apps. Each binding is authorized individually; catalog visibility alone grants no resource access.
4. When a service truly requires a secret, put it in an appropriately scoped Key Vault. Configuration contains a **Key Vault reference URI**, not the value. The runtime or supported Container Apps Key Vault secret reference resolves it using that workload's authorized managed identity and network path. The identity needs access to both the configuration source and the specific vault secret. Verify refresh/rotation behavior for each chosen integration.
5. Platform deployment assigns only reviewed roles at the narrowest practical scope; identities for portal, workers, previews and publisher are separate. Shared service administrators own secrets, rotation, audit, access reviews and revocation. Never grant every generated app broad read access to a shared vault.
6. Record resource IDs and binding versions with the approved profile and release evidence. Fail closed when bindings, authorization, network access, secret resolution or policy checks fail. Remove access as part of preview cleanup.

Whether App Configuration or a database is the authoritative binding registry, and how per-app secret isolation is implemented, are **open design decisions**. The design above does not imply these controls have been deployed.

## Decisions and gates before provisioning

1. Select the authorized GitHub organization, platform owners, GitHub App installation scope and required-check enforcement. The public development repository is not proof of organization enforcement.
2. Assign owners and approve or reject reuse of the existing Foundry account and any shared registry, vault, networking or telemetry. Inventory and reference resources rather than duplicating them.
3. Establish region, subscription/RG scope, access and data-residency requirements, workload sizing, budgets, alerts, retention, resilience and a preview isolation threat model.
4. Register the SPA/API, assign Entra roles, define workload identities and RBAC, and validate human reviewer separation.
5. Produce reviewed IaC and a non-destructive deployment preview; explicitly approve the infrastructure plan, permissions and costs before deploying or changing shared resources.

References: [App Configuration and Key Vault references](https://learn.microsoft.com/en-us/azure/azure-app-configuration/use-key-vault-references-dotnet-core), [Container Apps secret management](https://learn.microsoft.com/en-us/azure/container-apps/manage-secrets), [Azure managed identities](https://learn.microsoft.com/en-us/entra/identity/managed-identities-azure-resources/overview).
