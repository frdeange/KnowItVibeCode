# Product vision and experience

## The problem

Employees can prototype software rapidly, but isolated prototypes may duplicate existing solutions, use unsupported technology, expose sensitive data or bypass corporate review. The aim is to retain the speed and approachability of conversational creation while giving the platform team enforceable standards, traceability and controlled deployment.

The experience reference illustrates a challenge, a conversation that clarifies requirements, visible activity, a repository and a running preview. It is not evidence of implementation or permission to copy assets. Establish a partner-approved design system; obtain approved logo, fonts, colors and accessibility requirements before applying branded assets.

## Users

- **Creator:** signs in, describes the problem, clarifies scope, chooses reuse when appropriate, follows development, tries a preview and requests publication.
- **Reviewer:** receives publication and exception requests, reviews evidence and records a decision. A creator cannot approve their own publication.
- **Platform owner:** defines approved profiles, templates, resource bindings, limits, controls and exceptions.
- **Development executor:** an isolated technical identity, not an employee, that works only within an authorized job and project.

## Intended journey

1. **Enter and resume.** Sign in with the corporate Entra tenant. See privately owned attempts, including drafts and prior decisions. Quotas are server-enforced per immutable tenant and user IDs.
2. **Describe and clarify.** Start with a challenge in a chat. The scope assistant asks targeted follow-up questions, responds to the employee's answers and proposes a goal and testable acceptance criteria. The user can correct and confirm the brief. The scope assistant is distinct from the coding agent.
3. **Avoid duplication.** Search an authorized, discoverable catalog using keyword and semantic matching on approved summaries. Explain matches and offer reuse, resume or request access. Strong matches prevent creation unless a reviewer approves a justified exception. An unavailable search is explicitly pending, not “no match.” Never expose private drafts.
4. **Prepare the challenge.** After explicit confirmation that the challenge may be public and duplicate clearance, a preparation agent requests creation of a public MVP repository and a parent issue containing the confirmed business brief. It does not choose a stack or template. Do not publish private drafts, secrets, personal data or customer information.
5. **Build within the standard.** Trusted GitHub-side automation initializes the repository from an approved, versioned central platform source. A GitHub coding agent receives the issue, prepares actionable work, implements it and opens a PR. Independent checks enforce the standard. Show actual preparation, issue, agent, PR and check states separately.
6. **Preview.** Deliver an authenticated, isolated Azure preview built from verified changes. It lasts 24 hours, warns before expiry and can be recreated subject to quota. It contains no production secrets or data.
7. **Approve publication.** A separate reviewer sees the owner, target, resource plan, policy/template versions, checks and image digest. Only an explicit approval permits publishing the same validated image digest to a separate corporate **demo** target. Denial blocks release; material changes require another decision. Inform the creator and retain an audit trail.

## Pilot demo

The pilot challenge is an interactive cube application: users draw 3D cubes with the mouse, select one and rotate it. [Its detailed acceptance criteria](../platform/cube-demo.md) define the demonstrable result. The demo must go from signed-in conversation to a functioning preview and a subsequent user-requested iteration; it must also show a duplicate decision, a policy violation blocked outside the chat, and separate publication approval.

## Scope and guardrails

- One supported profile, Python/FastAPI backend and React/TypeScript frontend. The employee does not choose the infrastructure.
- No production deployment, arbitrary external data integration, import of arbitrary prototypes or multi-stack marketplace in the first pilot.
- Generated MVP repositories and issues are public. Use fictional or explicitly public-safe material only; authenticated portal drafts remain private and are never published automatically without explicit confirmation.
- The backend, not the model or browser, owns authorization, quota reservation, provisioning, release decisions and audit.
- Record what is real, simulated, blocked or not yet available. Never show mock issues or generated prose as actual GitHub or deployment status.
- The reference video, partner design references and fictional test data are not customer-data approval. Do not collect sensitive or personal data in the local test.

## Current evidence

- **Working local proof:** multi-turn scope chat calls the versioned USPO Foundry Prompt Agent through the project Responses API using Azure CLI Entra authentication. It returns a validated brief with 2-5 acceptance criteria, sends the transcript with storage disabled, and does not persist the conversation. The production portal managed identity and its Foundry role assignment are not yet wired or verified.
- **Implemented, not live-integrated:** Entra token-verification API, browser sign-in implementation, starter, profile checks and a platform workflow draft. Actual Entra registrations, role assignments and independent organization enforcement remain unverified.
- **Separate offline prototype:** browser-local history and sample keyword catalog in demo mode. They are not employee-scoped history, an organizational catalog or agent output.
- **Missing:** durable history, transactional quotas, permission-aware search, the hidden preparation agent, repository/issue automation, a coding agent, isolated previews, notifications and approval/promotion.

## Success measures

Measure completed challenge-to-preview flows, useful reuse suggestions, policy violations blocked, quota and preview enforcement, reviewer evidence completeness and user satisfaction. Report costs and elapsed time from measured telemetry rather than unverified estimates.
