# KnowIt Build Studio

KnowIt Build Studio is a proposed enterprise-governed application creation
portal for Knowit. An employee describes a workplace challenge in ordinary
language; a conversational AI helps turn it into a clear, reviewable brief.
After the employee confirms the brief and it passes the organization's
authorization and reuse checks, a separate delivery flow prepares a GitHub
repository and asks a coding agent to build the application against centrally
maintained engineering standards.

The goal is to make application creation accessible without making every
employee responsible for choosing a stack, setting up infrastructure, or
learning the organization's delivery controls. The employee describes the
problem and the intended outcome. Trusted platform automation—not the
conversational agents—selects and applies the approved engineering baseline,
validates the resulting code, and controls any deployment.

> **Status: pilot in progress; not an end-to-end product.** The portal has a
> working local conversation with a versioned Microsoft Foundry Prompt Agent
> and an in-session review of the proposed public brief.
> Repository creation, the preparation agent, GitHub coding-agent execution,
> durable employee history, catalog and quota controls, previews, and
> publication approval are not yet integrated.

## The idea

The user starts with a challenge, not a template or a blank code editor. For
example: “Teachers need a simple way to track classroom equipment loans.” The
conversational agent asks focused questions about users, workflow, and desired
outcomes, then proposes a concise brief and observable acceptance criteria.
The employee can correct it and explicitly confirm what may be shared.

Once approved, the brief moves into a controlled software-delivery process:

1. **Describe and clarify.** The employee discusses the challenge with the
   conversational agent. It produces a business-focused brief; it does not
   select technology, create a repository, or deploy anything.
2. **Protect and confirm.** The portal keeps drafts private, checks the
   employee's authorization and creation limits, looks for similar approved
   applications, and asks the employee to confirm the exact public-safe brief
   before any public GitHub action.
3. **Prepare the work.** A separate, hidden preparation agent requests a
   public MVP repository and a GitHub issue containing only the confirmed
   brief. It can know the naming and issue conventions; it does not need to
   know the application's stack or template.
4. **Apply the standard.** Trusted GitHub-side bootstrap retrieves a reviewed,
   immutable revision of the central platform repository and initializes the
   approved starter and instructions. The baseline is selected by platform
   automation, not by either portal agent or the employee.
5. **Build and validate.** A GitHub coding agent works on the issue and
   proposes a pull request. Independent checks evaluate the candidate against
   the centrally maintained profile and policy.
6. **Preview safely.** A validated build can be published to an isolated,
   authenticated, temporary Azure preview. Generated code is untrusted and
   must not receive portal data, production secrets, or privileged deployment
   identities.
7. **Review and promote.** A separate reviewer can approve or reject
   publication to a non-production corporate demo target. If approved, the
   system promotes the same validated image digest; it does not rebuild
   different code after approval.

This separation is intentional: conversational AI helps people describe what
they need; trusted platform services decide what actions are authorized; and
the GitHub-side coding agent implements the confirmed work within the approved
engineering baseline.

## Users and responsibilities

| Role or component | Responsibility |
|---|---|
| **Creator** | Describes the challenge, reviews and confirms the brief, follows actual delivery status, and tries an authorized preview. |
| **Conversational agent** | Conducts business-level discovery and proposes a structured brief. It has no GitHub tools, template knowledge, or deployment authority. |
| **Preparation agent** | A planned hidden agent that requests repository and issue creation from a controlled service. It handles naming and the confirmed handoff, not technology selection. |
| **Provisioning service** | A planned deterministic control point for authorization, public visibility, naming, quotas, duplicate decisions, explicit confirmation, idempotency, and narrowly scoped GitHub mutations. |
| **GitHub coding agent** | A planned GitHub-side worker that implements an issue after trusted bootstrap and proposes changes for review. It is separate from the Foundry agents. |
| **Platform owner** | Maintains the approved starter, profiles, instructions, checks, shared-resource bindings, and policy exceptions in the central platform source. |
| **Reviewer** | Independently reviews evidence and decides whether a validated artifact may be promoted to the corporate demo target. A creator cannot approve their own publication. |

Models, generated briefs, generated code, and pull requests are treated as
untrusted input. Authorization, quota enforcement, repository visibility,
policy checks, audit, and deployment decisions belong to services and
independently controlled automation—not to model instructions.

## Main pieces

### 1. Build Studio portal

The portal is the employee-facing authoring product. Its React/TypeScript
frontend presents the challenge conversation and, in the intended product,
private project history, catalog matches, delivery progress, preview access,
and review requests. Its FastAPI backend is responsible for employee identity,
authorization, state, and controlled orchestration.

The current portal includes a multi-turn chat API, a Foundry client, Entra token
verification code, and a separate local development harness. The authenticated
browser/API integration is not yet a complete production deployment. The local
chat is developer-only and uses a local access code; it is not corporate
employee authentication.

### 2. Microsoft Foundry conversational agent

The challenge-intake agent is a versioned Prompt Agent in the dedicated **USPO**
Foundry project. The portal sends the conversation to the project Responses API
using Microsoft Entra authentication. The agent asks clarifying questions and
can return a typed brief with a goal and 2–5 acceptance criteria. It has no
tools and cannot search company systems, create GitHub resources, choose a
technical profile, or deploy applications.

The conversation is not currently persisted. Requests disable response
storage, and the portal validates the returned structure rather than assuming
model output is valid. In Azure, the portal runtime will need its own managed
identity and a least-privilege Foundry role; that runtime identity and access
have not yet been verified.

### 3. Hidden preparation and controlled GitHub handoff

The preparation agent is a proposed, separate part of the flow. It receives
only the confirmed business brief and requests controlled actions. It should
not carry stack, starter, or infrastructure knowledge: those change in one
central platform source rather than needing synchronized prompts in multiple
agents.

Before any public repository or issue is created, a trusted service must check
the requesting employee's authorization, exact approved owner and visibility,
public-safe content, naming rules, duplicate status, quota, and idempotency.
Only the explicitly confirmed brief and acceptance criteria may be published.
Raw conversation history, secrets, customer information, personal data, and
private drafts must not be sent to a public repository.

### 4. Central platform repository

[`KnowItVibeCode-Platform`](https://github.com/frdeange/KnowItVibeCode-Platform)
is the central source for generated-application engineering standards. It is
separate from this portal repository. Its current candidate baseline contains
the `internal-web@1` starter, a machine-readable profile, a profile validator,
and a draft GitHub enforcement design. Project CI checks out a pinned central
revision; this validates the selected baseline but does **not** bootstrap
generated repositories or independently enforce their merge rules.

The portal and its conversational agents do not need to mirror or select
templates. A future trusted bootstrap will retrieve a reviewed, immutable
platform revision and record which revision was applied to each generated
repository. Centralizing this material reduces drift and makes policy and
starter updates reviewable in one place.

### 5. GitHub repositories, coding agent, and checks

Generated MVP repositories are currently intended to be **public**. A public
development repository is not approval to publish sensitive content and does
not authorize Azure deployment or access to corporate data.

The target GitHub flow consists of a narrowly scoped provisioning identity,
the trusted bootstrap, a challenge issue, the GitHub coding agent, pull
requests, and independent policy checks. Repository creation, automated issue
handoff, coding-agent assignment, and organization-owned required checks are
not yet active. A workflow or `CODEOWNERS` file copied into a generated
repository is not, on its own, an independent security boundary.

### 6. Azure runtime and shared services

The Azure design separates two environments:

- **USPO — portal side:** dedicated Foundry, registry, Container Apps
  environment, and telemetry for Build Studio. These are portal resources;
  generated applications must not inherit access to them.
- **Deployment — generated-app side:** isolated previews and an approved
  non-production demo target. It may also host platform-approved shared
  services for generated apps, such as a separate Foundry deployment, registry,
  or telemetry.

Shared services are not implicitly available to every application. A platform
owner must publish approved non-secret resource bindings in a controlled,
versioned registry and authorize each workload with its own identity and
narrowly scoped permissions. Microsoft Entra and managed identities are the
default; Foundry API keys are not used. **Key Vault is for unavoidable
secrets, not a general resource catalog.** A generated application must never
receive portal credentials or another application's access.

The portal, worker, preview runtime, and publisher need distinct identities.
Untrusted generated code must run outside the portal environment without
production data or privileged Azure access. Resource inventory, runtime
deployment, preview isolation, shared bindings, identity assignments, budgets,
and cleanup remain subject to verification and approval.

### 7. Preview, approval, and publication

The intended preview is a short-lived, authenticated, isolated deployment
created from a validated build, with automatic expiry and cleanup. It is not
production. Publication is a separate, human-reviewed action to a corporate
demo target. The approval record should identify the exact code, policy and
template revisions, checks, target, and image digest. The publisher identity
must be separate from the creator and coding agent.

No Azure preview, release publisher, human approval workflow, or same-digest
promotion is currently implemented.

## Trust and data boundaries

- **Private portal drafts vs. public GitHub:** drafts and conversation history
  remain private. Public sharing requires explicit confirmation of the exact
  brief that will be posted.
- **Business discovery vs. software engineering:** portal agents discuss
  desired outcomes; a trusted GitHub-side process selects engineering
  conventions from the central repository.
- **Portal infrastructure vs. generated apps:** the USPO portal environment
  is separate from the Deployment environment. An app binding is explicit,
  scoped, and authorized—not inherited from a resource-group name.
- **Untrusted code vs. privileged operations:** generated code and PRs receive
  no portal database credential, production secret, or publisher identity.
  Independent controls validate before any deployment.
- **Draft, preview, and demo:** each has a different purpose and access
  boundary. A preview is not a production deployment; an approved demo is not
  production.
- **Real status vs. mock UI:** show actual GitHub issues, PRs, checks, and
  deployment states only when integrated. A demo prototype or generated
  summary must never be represented as a real external action.

## Current implementation status

| Capability | Status |
|---|---|
| Portal source layout | Frontend and API are under [`apps/portal/`](apps/portal/). This is the authoring product, not the generated-app starter. |
| Foundry intake agent | A versioned Prompt Agent exists in the USPO project and has been exercised with fictional multi-turn input through Entra-authenticated local calls. |
| Portal agent client | The API can call the configured agent and validate its structured reply. Production managed-identity configuration and Foundry role assignment remain unverified. |
| Public brief review | The chat lets users edit and preview the title, goal and criteria intended for a public GitHub issue. Confirmation is session-only; it is not saved or sent to GitHub. |
| Entra login and API verification | SPA and API verification code exist. Partner app registrations, role assignments, and an end-to-end signed-in deployment test remain outstanding. |
| Conversation storage | Not implemented. The current conversation is held by the client during the interaction; no durable history or retention system is connected. |
| Catalog, duplicate handling, and quotas | Product requirements are documented; employee-scoped catalog, transactional quotas, and duplicate enforcement are not implemented. |
| Preparation agent and repository creation | Not implemented. No generated repositories or issues are created by the current portal. |
| Central platform baseline | Public central repository and candidate baseline exist. Trusted generated-repository bootstrap and independent merge enforcement remain outstanding. |
| GitHub coding-agent execution | Not implemented or verified for this workflow. |
| Azure preview and demo publication | Not implemented. Required infrastructure, isolation, identity, reviewer workflow, and digest promotion have not been established. |
| Offline frontend prototype | A separate demo mode exists with browser-local sample data. It does not represent live authentication, catalog, agent, GitHub, or deployment activity. |

The detailed [roadmap](docs/roadmap.md) and [issue tracker](https://github.com/frdeange/KnowItVibeCode/issues)
are the source of actionable work. This README describes the product and its
boundaries; it is not a claim that the target architecture is already
operational.

## Repository layout

```text
apps/
  portal/       Employee-facing authoring UI, API, identity and Foundry client
docs/           Product vision, architecture, infrastructure and roadmap
platform/       Pilot acceptance criteria (not the generated-app template)
.github/        CI for this project repository
```

Generated application templates, profiles, and platform policy live in the
separate central platform repository, not under this portal's source tree.

## Documentation and references

- [Product vision and intended employee journey](docs/product.md)
- [Architecture and trust boundaries](docs/architecture.md)
- [Azure infrastructure and shared-resource contract](docs/azure-infrastructure.md)
- [Roadmap and evidence](docs/roadmap.md)
- [Run the portal and local chat](apps/portal/README.md)
- [Central application starter](https://github.com/frdeange/KnowItVibeCode-Platform/tree/06013a73cc6c3d47840641a67cba01c19386f93c/templates/internal-web)
- [Central platform GitHub-gate design](https://github.com/frdeange/KnowItVibeCode-Platform/blob/06013a73cc6c3d47840641a67cba01c19386f93c/platform/github/README.md)
- [Cube pilot acceptance criteria](platform/cube-demo.md)
- [Project issues and milestones](https://github.com/frdeange/KnowItVibeCode/issues)

## Project CI and contribution safety

[Project CI](.github/workflows/project-ci.yml) validates a pinned revision of
the central platform profile and runs portal lint, type checks, tests, and
builds on pull requests and pushes to `main`. The platform check passes for its
pinned central source; this is project validation, **not** an independently
administered merge gate for generated applications.

Portal CI requires GitHub Actions repository variables `CI_PYPI_INDEX_URL` and
`CI_NPM_REGISTRY`, set to approved, credential-free HTTPS proxies accessible
from GitHub-hosted runners and safe to disclose in a public repository. If they
are absent, the portal jobs fail the configuration gate instead of silently
using another package source. Never attach Azure deployment credentials,
private-system access, or privileged runners to untrusted public pull-request
jobs.

This repository is public. Do not commit access codes, tokens, credentials,
private customer information, personal data, `.env` values, or
deployment-specific configuration. The reference video and local environment
files are excluded from Git.
