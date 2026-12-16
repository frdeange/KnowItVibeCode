# Azure infrastructure and shared-resource contract

## Scope and actual state

The pilot targets an authorized non-production Azure subscription and Entra tenant. Keep the actual tenant, subscription, resource names and endpoints in authorized deployment configuration outside this public repository. Always explicitly select the subscription for management operations; do not rely on the Azure CLI default. This is a non-production partner demo, not approval for production deployment.

| Item | Evidence / status | Decision |
|---|---|---|
| Azure subscription / tenant | User supplied; management access verified. | Target for pilot only. |
| Portal Foundry | The dedicated portal deployment returned a valid scoping reply to a synthetic challenge using Azure CLI and Microsoft Entra. | Does not validate the hosted portal's managed identity, network path or capacity. Do not bind generated apps to this account. |
| Entra portal/API | Identity verification code exists; the two app registrations, role assignments and interactive test remain outstanding. | Directory administrator to create/authorize; ownership and lifecycle to be agreed. |
| Other platform resources below | No project-specific deployment or end-to-end readiness has been demonstrated. | Proposed; inventory candidate shared services before creating anything. “Not verified” is not “absent.” |

This is a **draft design/inventory**, not a deployment-ready, WAF-verified infrastructure plan. Region, SKU, network topology, budget, retention, resilience, data residency and reuse permissions require platform-owner review. No resources are created or changed by this document.

## Azure resource boundaries

The pilot uses two Azure resource groups with distinct purposes. The portal's Fabric SQL database belongs to a separate Fabric workspace on the portal side of the trust boundary. The labels below describe roles, not resource names.

| Boundary | Owns | Does not provide |
|---|---|---|
| Portal | Build Studio's frontend and API, dedicated Container Apps environment, Foundry, ACR and telemetry. Employee conversations, catalog, quotas and audit are portal-owned data. | Runtime, images, model access or credentials for generated apps. |
| Generated apps | App-specific preview and demo deployments, plus shared resources from which the platform can grant approved bindings, including Foundry, ACR and telemetry. | Access to portal resources, an entitlement to every shared service, or access to another app's data. |

A resource group is an administrative boundary, not a sandbox. Enforce the split with separate identities, scoped RBAC, network policy and per-app access controls. The portal submits authorized jobs; only the trusted delivery identity provisions or promotes generated apps. Do not run untrusted generated code in the portal's environment. Keep the approved demo target separate from preview execution even though both belong to the generated-app side.

## Resource inventory and ownership

| Component | Intended resource / scope | Sharing / purpose | Status and prerequisite |
|---|---|---|---|
| Resource groups and tags | `Microsoft.Resources/resourceGroups` | Dedicated portal group and separate generated-app group. | Both groups verified; establish tags, budget and permissions. |
| Portal runtime | `Microsoft.App/managedEnvironments` + `Microsoft.App/containerApps` | Dedicated to the portal API/frontend. | Container Apps environment not yet verified in the configured portal group. Confirm its resource ID and verify HTTPS, network ingress, scaling and health before claiming a live deployment. |
| Development worker | `Microsoft.App/jobs` or other isolated execution pool | Per-job isolated workspace and narrowly scoped temporary GitHub access. | Technology and untrusted-code isolation still require a spike; do not assume a Container Apps Job alone is a sufficient sandbox. |
| Preview runtime | Separate Container Apps environment/apps or equivalent verified isolation | Per-app short-lived preview, 24-hour TTL, authenticated access, quota and cleanup; no production data. | Not provisioned; confirm egress, isolation, cost caps and cleanup. |
| Corporate demo target | Separate Container Apps environment/app | Dedicated promotion target for approved artifacts; not production. | Not provisioned; publisher-only identity and independent approval required. |
| Container registry | `Microsoft.ContainerRegistry/registries` | Portal ACR for portal images; generated-app ACR for approved app artifacts. Retain the digest and scan evidence for immutable promotion. | A registry is visible in each group; verify private access, retention, scoped pull/push permissions and scanning. |
| Foundry | `Microsoft.CognitiveServices/accounts` and model deployments | Portal scoping model and planned catalog embeddings; separate account for approved generated-app bindings. Microsoft Entra only, with Azure RBAC and no API keys. | Portal scoping passed a local test; the portal embedding deployment, its Entra permissions, and the generated-app endpoint and deployment remain unverified. |
| Relational data | SQL database in Microsoft Fabric, in a portal-owned workspace | Transactional history, decisions, quota reservations, catalog, embeddings and audit. No access for generated apps. | Workspace and interactive Entra SQL access verified; the empty initial catalog schema is provisioned and read back. Portal API persistence, managed-identity access, backup/restore and retention still need validation. |
| Queue | `Microsoft.ServiceBus/namespaces` / queue, or approved equivalent | Bounded, durable dispatch; at-least-once delivery with idempotent consumers. | Proposed; assess quota, delivery, dead-letter and worker identity. |
| Configuration | `Microsoft.AppConfiguration/configurationStores`, or a platform-owned versioned binding registry | Non-secret, environment-specific shared resource identifiers and bindings. | Optional shared service; choose owner and entitlement model before implementation. |
| Secrets | `Microsoft.KeyVault/vaults` | Store only unavoidable secrets/certificates, scoped by environment and trust boundary. | Candidate existing or new; enable RBAC, auditing, network controls, soft delete and purge protection per policy. |
| Identity | `Microsoft.ManagedIdentity/userAssignedIdentities` and Entra app registrations | Separate portal, worker, preview and publisher identities; workload federation where supported. | Not configured; define least-privilege role assignments and owners. |
| Telemetry | `Microsoft.OperationalInsights/workspaces` + `Microsoft.Insights/components` | Dedicated portal telemetry and separately governed generated-app telemetry. | Application Insights is visible in both groups. Verify workspace access and retention; no prompt/secret payload logging by default. |
| Network / DNS | VNets, subnets, private endpoints, private DNS and egress controls where approved | Isolate data/registry/secret endpoints; provide authenticated ingress. | Topology, firewall, DNS, access from Actions and cost must be validated together. |
| Scheduled cleanup | Container Apps Job or approved scheduler | Enforce preview expiry and reconcile orphan resources. | Not implemented; verify behavior when deletion fails or a worker crashes. |

Entra app registrations and GitHub organization/app/rulesets are dependencies but are not Azure resource-group resources. A GitHub App and GitHub Actions OIDC federation require separate GitHub-side administration.

OneLake reporting and replica customization are not MVP deliverables. Fabric SQL [mirrors supported tables by default](https://learn.microsoft.com/en-us/fabric/database/sql/mirroring-overview), and [operational row and object permissions do not propagate](https://learn.microsoft.com/en-us/fabric/database/sql/mirroring-limitations). Use synthetic test data until the workspace and replica access are reviewed for real employee data.

## Azure delivery from a public GitHub repository

The public platform repository can host the deployment workflow, but does not grant Azure permissions or establish an independently administered required check. Generated MVP repositories are public; an organization or other independently controlled enforcement mechanism may still be necessary.

- Use [GitHub Actions OIDC federation to Azure](https://docs.github.com/actions/how-tos/security-for-github-actions/security-hardening-your-deployments/configuring-openid-connect-in-azure), not a stored Azure client secret. Scope the Entra federation to the exact repository and a protected deployment environment. Require deployment from the protected branch and independent approval where supported; verify that fork PRs and ordinary CI cannot assume the deployment identity.
- Grant `id-token: write` only to trusted deployment jobs. Use distinct Azure identities scoped to portal releases and generated-app delivery, with only the required roles in each boundary. Keep environment-specific identifiers in GitHub Environment configuration and use workload managed identities for runtime access.
- Do not deploy from PR events or run untrusted generated code in a job that can authenticate to Azure. Avoid printing internal infrastructure values or user data to public Actions logs and artifacts.
- These are prerequisites for configuring deployment; the repository does not yet have an authorized federation or deployment workflow.

## How shared resources are discovered and consumed

**Key Vault is for secrets, not the entire resource catalog.** Use the following process for shared resources in the generated-app group. Dedicated portal services are never candidates for app bindings:

1. A platform owner registers each approved binding in a versioned, access-controlled configuration store (Azure App Configuration if adopted; otherwise a platform-owned equivalent). Record environment, resource type and Azure resource ID, non-secret endpoint, authentication method, owner, allowed workload/profile, version and lifecycle. Validate bindings against policy at provisioning time.
2. Non-secret identifiers/endpoints can be injected by trusted deployment configuration. They are not credentials; do not put access tokens, private keys or connection strings in source control, issues, logs, browser bundles or deployment outputs.
3. Use Microsoft Entra and a workload's **own managed identity** for Foundry. Prefer the same pattern for ACR, Service Bus and other supported services. Do not distribute a shared master credential to generated apps. Authorize each binding at the narrowest available scope; catalog visibility alone grants no resource access. If a service cannot enforce the required per-app isolation, use a dedicated resource or do not offer it as a shared binding.
4. When a service truly requires a secret, put it in an appropriately scoped Key Vault. Configuration contains a **Key Vault reference URI**, not the value. The runtime or supported Container Apps Key Vault secret reference resolves it using that workload's authorized managed identity and network path. The identity needs access to both the configuration source and the specific vault secret. Verify refresh/rotation behavior for each chosen integration.
5. Platform deployment assigns only reviewed roles at the narrowest practical scope; identities for portal, workers, previews and publisher are separate. Shared service administrators own secrets, rotation, audit, access reviews and revocation. Never grant every generated app broad read access to a shared vault.
6. Record resource IDs and binding versions with the approved profile and release evidence. Fail closed when bindings, authorization, network access, secret resolution or policy checks fail. Remove access as part of preview cleanup.

Whether App Configuration or a database is the authoritative binding registry, and how per-app secret isolation is implemented, are **open design decisions**. The design above does not imply these controls have been deployed.

## Decisions and gates before provisioning

1. Select the authorized GitHub organization, platform owners, GitHub App installation scope and required-check enforcement. The public development repository is not proof of organization enforcement.
2. Verify the portal runtime and proposed data store, and confirm the generated-app model binding. Assign owners and approve individual shared bindings for generated apps. Reference approved resources rather than duplicating them.
3. Establish region, subscription/RG scope, access and data-residency requirements, workload sizing, budgets, alerts, retention, resilience and a preview isolation threat model.
4. Register the SPA/API, assign Entra roles, define workload identities and RBAC, and validate human reviewer separation.
5. Produce reviewed IaC and a non-destructive deployment preview; explicitly approve the infrastructure plan, permissions and costs before deploying or changing shared resources.

References: [App Configuration and Key Vault references](https://learn.microsoft.com/en-us/azure/azure-app-configuration/use-key-vault-references-dotnet-core), [Container Apps secret management](https://learn.microsoft.com/en-us/azure/container-apps/manage-secrets), [Azure managed identities](https://learn.microsoft.com/en-us/entra/identity/managed-identities-azure-resources/overview).
