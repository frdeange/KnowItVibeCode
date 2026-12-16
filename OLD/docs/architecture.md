# Architecture and trust boundaries

This is the target architecture, not a statement that all services exist. The [roadmap](roadmap.md) distinguishes working components from proposed work.

```mermaid
flowchart LR
  Employee[Employee] --> Portal[Portal SPA and API]
  Entra[Microsoft Entra ID] --> Portal
  Portal --> Database[(Fabric SQL database)]
  Portal --> Catalog[Permission-aware app catalog]
  Catalog --> Database
  Catalog --> Embeddings[Foundry embeddings]
  Portal --> Scope[Conversational agent / Foundry]
  Portal --> Queue[Bounded work queue]
  Queue --> Prepare[Preparation agent and controlled provisioning]
  Prepare --> GitHub[Public MVP repository / challenge issue]
  GitHub --> Bootstrap[Trusted GitHub bootstrap / central platform]
  Bootstrap --> Coder[GitHub coding agent / PR]
  Coder --> Checks
  GitHub --> Checks[Independent platform checks]
  Checks --> Registry[Validated image in ACR]
  Registry --> Preview[Isolated, expiring preview]
  Employee --> Preview
  Reviewer[Independent reviewer] --> Approval[Approval and audit]
  Registry --> Publisher[Restricted release publisher]
  Approval --> Publisher
  Publisher --> Demo[Separate corporate demo target]
```

## Responsibilities

| Component | Trust boundary / responsibility |
|---|---|
| Browser | Entra authorization-code + PKCE; holds no deployment credentials. The local access-code harness is a developer-only proof, not an enterprise identity system. |
| Portal API | Validate Entra token, delegated scope and roles; own user authorization, privacy, quotas, duplicate gate, job dispatch, audit and state transitions. Treat model output as untrusted. |
| Conversational agent | A versioned Foundry Prompt Agent in the USPO project asks business questions and proposes a structured brief. It has no tools or GitHub, technical profile selection, provisioning or approval authority. The portal calls its Responses endpoint; production managed-identity permissions remain unverified. |
| Preparation agent | Planned hidden agent requests a public MVP repository and issue after confirmation; it knows naming and preparation, not technology profiles or templates. A trusted service checks authorization, public visibility, duplicate clearance and idempotency before any GitHub mutation. |
| GitHub coding agent | Planned GitHub-side coding agent implements the confirmed issue and opens a PR after trusted bootstrap. Programmatic assignment, entitlements, credentials, execution isolation and progress reporting must be proven. It is not the portal's Foundry agent. |
| GitHub | Source of truth for real repository, issues, PR and checks. A narrowly scoped GitHub App is a candidate for provisioning; its exact repository-creation scope and coding-agent assignment compatibility remain to be verified. Portal projections consume authenticated webhooks with deduplication and reconciliation. |
| Platform policy | A separately controlled, versioned central GitHub source provides profiles, starter, instructions and independent checks. Trusted GitHub-side bootstrap selects the approved baseline; neither portal agent selects it. Copied CI and `CODEOWNERS` alone are not a security boundary. |
| Preview | Run an approved candidate image in constrained, isolated non-production infrastructure; no portal database credential, production secrets or privileged identity. Authenticate users, constrain egress/resources and expire automatically. Verify sandboxing against untrusted generated code. |
| Publisher | Separate identity and deployment path. Enforce reviewer separation and authorization against exact immutable release inputs; approve and promote the same validated digest only. |

## Azure deployment boundaries

- **Portal:** Build Studio runs with its own Container Apps environment, Foundry, registry and telemetry. Its Fabric SQL database lives in a portal-owned Fabric workspace, not in the Azure resource group for generated apps. Conversation history, quotas and employee audit data stay on the portal side.
- **Generated apps:** Previews and approved demo deployments use separate infrastructure from the portal. Apps may consume shared services from the generated-app resource group only through approved per-app bindings.

The cross-boundary handoff is an authorized job to the delivery workflow, not shared portal credentials or resource access. A resource group alone does not isolate code or data. See the [Azure resource boundaries and binding contract](azure-infrastructure.md#azure-resource-boundaries).

## State and failure handling

- Persist immutable employee identity, conversations, drafts, decisions, quota reservations, GitHub links, run state, artifact digest and audit events in the portal's own database. Define retention and privacy with the partner before employee data is collected.
- Confirm scope, explicit public publication and the duplicate decision **before** repository provisioning. Do not publish the conversation or private drafts; publish only the confirmed public-safe brief. Recheck before creation, make dispatch and webhook processing idempotent and avoid duplicate issues on retry.
- Handle unavailable catalog, GitHub, model, quota and Azure services as explicit states. Never silently create work, assume no match, or show simulated results as live.
- Keep secrets out of prompts, logs, source and issues. An agent's output, generated code and PR are untrusted; validate and authorize at independent boundaries.
- Only a trusted build/release process receives deployment rights. Workers and generated apps cannot use the publisher identity or change independent checks.

## Catalog similarity search

The portal API generates embeddings through an approved Foundry deployment using Entra. Store embeddings only for approved catalog summaries; regenerate them when the summary changes and compare only vectors generated by the same model version. Embed the minimum search text needed from the scoped challenge for lookup without indexing the draft or sending the conversation.

Search the live Fabric SQL database, not its OneLake replica. Filter by catalog discoverability before ranking, use exact cosine distance via [`VECTOR_DISTANCE`](https://learn.microsoft.com/en-us/sql/t-sql/functions/vector-distance-transact-sql?view=fabric-sqldb), and complement it with title, keyword and tag matches. The pilot does not require an approximate vector index or a separate search service.

The API presents authorized matches with reuse or request-access options. Calibrate strong matches against representative examples, including similar topics that are not duplicates. The portal service, not the model or the raw distance score, enforces the duplicate decision and reviewer exceptions before provisioning. An unavailable search leaves the decision pending.

## Stack contract

`internal-web@1` governs repositories created from the internal web starter, not the [Build Studio portal](../apps/portal/). The portal is the authoring product and has its own dependency and build configuration. Generated applications do not import or deploy portal code; their starter and approved platform profile define their stack and checks. Project CI validates a pinned commit of the [central platform repository](https://github.com/frdeange/KnowItVibeCode-Platform) without maintaining a local copy. Trusted bootstrap and independent enforcement are not yet established.

The [platform profile](https://github.com/frdeange/KnowItVibeCode-Platform/blob/06013a73cc6c3d47840641a67cba01c19386f93c/platform/internal-web.json) and [validator](https://github.com/frdeange/KnowItVibeCode-Platform/blob/06013a73cc6c3d47840641a67cba01c19386f93c/platform/check_profile.py) enforce approved runtimes, dependency lines and package sources. The starter currently pins Python 3.13.18, FastAPI 0.165.1, React 19.2.9, TypeScript 6.0.3, Node 24.23.0 and associated locks. A 3D library needs separate approval. Container Apps, ACR, Bicep and GitHub Actions are the intended delivery platform, subject to security and cost validation.

For the portal only, [SQL database in Microsoft Fabric](https://learn.microsoft.com/en-us/fabric/database/sql/overview) is the selected MVP transactional store. It uses the Azure SQL engine, not PostgreSQL. The initial catalog schema is provisioned in `apps/portal/database/001_catalog.sql`, including separate entry, permission, and embedding tables with a 1536-dimension vector column. The schema is empty and the portal API does not use it yet; validate the SQL Server driver and Entra managed-identity connection from the deployed API before adopting them in the runtime. The embedding model and its dimensions must be confirmed before generating real embeddings.

## Security and operations

Use managed identity and Azure RBAC, federated GitHub Actions identities for trusted publishing, minimal per-job permissions, private networking where feasible, authenticated preview access and explicit egress restrictions. Separate portal, worker, preview and publication privileges. Scan dependencies, source secrets and final image; high/critical findings block unless an independently approved, expiring exception exists. Retain safe metadata, not prompts, tokens or sensitive payloads, in centralized telemetry.

The Azure component list, resource-sharing contract and unvalidated decisions are in [azure-infrastructure.md](azure-infrastructure.md).
