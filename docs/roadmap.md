# Roadmap and evidence

The [issue tracker](https://github.com/frdeange/KnowItVibeCode/issues) is the actionable source of work; the following is the sequence and acceptance intent, not a claim that a phase has been delivered.

## 0. Foundation — partially implemented

- Starter, pinned engineering profile, policy validator and candidate platform workflow exist and were locally tested. GitHub organization enforcement is not active.
- Scope conversation calls Foundry locally with a short-lived access-code harness and produces a proposed brief. It is not a coding agent.
- Entra token verification and SPA sign-in code exist, but actual registrations and a complete signed-in test are pending.
- A separate offline prototype uses sample catalog data and browser storage; it is not the live portal.

## 1. Product and UX foundation

Establish partner design direction, information architecture and accessibility; combine conversational intake with persistent project history and accurate status. Create an authenticated portal experience with explicit errors. Define privacy and retention.

## 2. Governed portal foundation

Implement durable per-user conversations/projects, transactional quotas and permission-filtered duplicate detection. A strong match blocks creation until reuse or approved exception; failed search is pending. Exercise two users and concurrency.

## 3. Real application creation

Validate a single isolated Copilot SDK + Foundry BYOK development worker against a real scoped GitHub App, issue-linked PR, independent required checks and observable usage. On confirmed scope and duplicate clearance, provision private repo + parent/task issues and show real progress.

## 4. Preview and approval

Build and scan a trusted artifact, deploy an authenticated 24-hour preview without production access, enforce cleanup/recreation quotas, and provide separate reviewer decisions. Promote exactly the approved image digest to a separate demo target.

## 5. Partner rehearsal

Demonstrate the [cube scenario](../platform/cube-demo.md), an iteration, duplication handling, an out-of-policy block, preview expiry, a rejection and an approved digest promotion. Capture evidence and remaining gaps. This is the first point at which the whole concept can be represented as operational.

## Dependencies and unresolved decisions

- Corporate GitHub organization and platform admin for independent checks, GitHub App and org policies.
- Entra registrations, roles and Azure resource owners; approval of Foundry reuse and exact subscription/resource boundaries.
- Preview isolation, networking, budgets, data handling, retention and operational ownership.
- User-facing request-access and exception-approval UX; production rollout and external integrations are out of scope.
- SDK worker licensing/authentication, PR behavior and usage attribution must be proven, not inferred.
