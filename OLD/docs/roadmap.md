# Roadmap and evidence

The [issue tracker](https://github.com/frdeange/KnowItVibeCode/issues) is the actionable source of work; the following is the sequence and acceptance intent, not a claim that a phase has been delivered.

## 0. Foundation — partially implemented

- Starter, pinned engineering profile, policy validator and candidate platform workflow exist and were locally tested. GitHub organization enforcement is not active.
- A versioned Foundry Prompt Agent is configured and has returned structured briefs through the local Entra-authenticated Responses API harness. It is not a coding agent; production portal identity access remains unverified.
- Entra token verification and SPA sign-in code exist, but actual registrations and a complete signed-in test are pending.
- A separate offline prototype uses sample catalog data and browser storage; it is not the live portal.

## 1. Product and UX foundation

Establish partner design direction, information architecture and accessibility; combine conversational intake with persistent project history and accurate status. Create an authenticated portal experience with explicit errors. Define privacy and retention.

## 2. Governed portal foundation

Validate the deployed portal identity against [Fabric SQL](https://github.com/frdeange/KnowItVibeCode/issues/4) and implement durable per-user conversations/projects and transactional quotas. Use [Foundry embeddings and keyword matches](architecture.md#catalog-similarity-search) for [permission-filtered duplicate detection](https://github.com/frdeange/KnowItVibeCode/issues/6). A strong match blocks creation until reuse or approved exception; failed search is pending. Exercise two users and concurrency. OneLake reporting is out of MVP scope.

## 3. Real application creation

Connect the configured Foundry conversational agent to the deployed portal identity and verify its least-privilege role; create a separate preparation agent. After explicit confirmation of a public-safe business brief, quota authorization and duplicate clearance, use a constrained provisioning service to create a public MVP repository and challenge issue. Trusted GitHub-side automation initializes an approved version from a central platform repository; the portal agents do not choose a stack or template. Prove the GitHub coding agent can be assigned, create an issue-linked PR and report real progress. Validate credentials, entitlements, isolation, independent required checks and usage attribution before claiming this flow works.

## 4. Preview and approval

Build and scan a trusted artifact, deploy an authenticated 24-hour preview without production access, enforce cleanup/recreation quotas, and provide separate reviewer decisions. Promote exactly the approved image digest to a separate demo target.

## 5. Partner rehearsal

Demonstrate the [cube scenario](../platform/cube-demo.md), an iteration, duplication handling, an out-of-policy block, preview expiry, a rejection and an approved digest promotion. Capture evidence and remaining gaps. This is the first point at which the whole concept can be represented as operational.

## Dependencies and unresolved decisions

- An authorized GitHub owner for public MVP repositories, trusted bootstrap from the central platform repository, and an independent check mechanism. Organization-level rules and GitHub App permissions may require a separate organization or plan.
- Entra registrations, roles and Azure resource owners; validate the portal runtime and each proposed shared binding in the separate generated-app boundary.
- Preview isolation, networking, budgets, data handling, retention and operational ownership.
- User-facing request-access and exception-approval UX; production rollout and external integrations are out of scope.
- SDK worker licensing/authentication, PR behavior and usage attribution must be proven, not inferred.
