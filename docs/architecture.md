# Architecture and trust boundaries

This is the target architecture, not a statement that all services exist. The [roadmap](roadmap.md) distinguishes working components from proposed work.

```mermaid
flowchart LR
  Employee[Employee] --> Portal[Portal SPA and API]
  Entra[Microsoft Entra ID] --> Portal
  Portal --> Database[(Portal database)]
  Portal --> Catalog[Permission-aware app catalog]
  Portal --> Scope[Scope assistant / Foundry model]
  Portal --> Queue[Bounded work queue]
  Queue --> Worker[Isolated coding worker]
  Worker --> GitHub[GitHub App / private repo / issues / PR]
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
| Scope assistant | Foundry model call proposes questions and structured brief. No GitHub write, resource provisioning or approval tools. It cannot authorize itself to act. |
| Coding worker | Candidate: isolated Copilot SDK worker with Foundry BYOK. This is a separate, unproven execution path, not the scope assistant or GitHub Copilot cloud agent. Verify SDK authentication, isolation, GitHub App access, linked PR and usage attribution before selecting it. |
| GitHub | Source of truth for real repository, issues, PR and checks. A narrowly scoped GitHub App supplies short-lived, per-repo credentials. Portal projections consume authenticated webhooks with deduplication and reconciliation. |
| Platform policy | Versioned profile, template and checks are controlled independently of each generated repo. Copied CI and `CODEOWNERS` alone are not a security boundary. |
| Preview | Run an approved candidate image in constrained, isolated non-production infrastructure; no portal database credential, production secrets or privileged identity. Authenticate users, constrain egress/resources and expire automatically. Verify sandboxing against untrusted generated code. |
| Publisher | Separate identity and deployment path. Enforce reviewer separation and authorization against exact immutable release inputs; approve and promote the same validated digest only. |

## State and failure handling

- Persist immutable employee identity, conversations, drafts, decisions, quota reservations, GitHub links, run state, artifact digest and audit events in the portal's own database. Define retention and privacy with the partner before employee data is collected.
- Confirm scope and finish the duplicate decision **before** repository provisioning. Recheck before creation, make dispatch and webhook processing idempotent and avoid duplicate issues on retry.
- Handle unavailable catalog, GitHub, model, quota and Azure services as explicit states. Never silently create work, assume no match, or show simulated results as live.
- Keep secrets out of prompts, logs, source and issues. An agent's output, generated code and PR are untrusted; validate and authorize at independent boundaries.
- Only a trusted build/release process receives deployment rights. Workers and generated apps cannot use the publisher identity or change independent checks.

## Stack contract

`internal-web@1` governs repositories created from the [internal web starter](../templates/internal-web/), not the [Build Studio portal](../apps/portal/). The portal is the authoring product and has its own dependency and build configuration. Generated applications do not import or deploy portal code; their selected starter and approved platform profile define their stack and checks.

The [platform profile](../platform/internal-web.json) and [validator](../platform/check_profile.py) enforce approved runtimes, dependency lines and package sources. The starter currently pins Python 3.13.18, FastAPI 0.165.1, React 19.2.9, TypeScript 6.0.3, Node 24.23.0 and associated locks. A 3D library needs separate approval. PostgreSQL 17 and SQLAlchemy/Psycopg/Alembic are proposed for portal persistence, not yet implemented. Container Apps, ACR, Bicep and GitHub Actions are the intended delivery platform, subject to security and cost validation.

## Security and operations

Use managed identity and Azure RBAC, federated GitHub Actions identities for trusted publishing, minimal per-job permissions, private networking where feasible, authenticated preview access and explicit egress restrictions. Separate portal, worker, preview and publication privileges. Scan dependencies, source secrets and final image; high/critical findings block unless an independently approved, expiring exception exists. Retain safe metadata, not prompts, tokens or sensitive payloads, in centralized telemetry.

The Azure component list, resource-sharing contract and unvalidated decisions are in [azure-infrastructure.md](azure-infrastructure.md).
