# Architecture

## System boundaries

```text
Employee / reviewer
        |
        v
Portal (drafts, confirmation, status)
        |
        | confirmed brief only
        v
Trusted platform control plane
  - profile and combination selection
  - repository provisioning
  - independent validation
  - approval and deployment coordination
        |
        +------> Separate generated application repository
        |
        +------> Temporary preview app in the portal's Container Apps environment
        |
        +------> Separate persistent application environment
```

The diagram describes logical responsibilities, not a commitment to deploy each box as a separate service. Keep the portal, platform control plane, generated repositories, previews, and persistent applications as explicit trust and operational boundaries even if early implementations share infrastructure.

## Trust and data flow

- Portal pages and APIs require an authenticated and authorized Microsoft Entra ID user. Draft conversation and unconfirmed content stay within the portal's authorized boundary.
- Intake starts with an idea, not a required project name. The agent proposes an editable name. Search authorized catalog metadata before extended clarification; a relevant match pauses that conversation until the employee chooses reuse or records a reason to continue separately. An early search does not publish or index the private idea.
- Only the exact brief and artifacts reviewed and confirmed for publication may be sent to a generated repository.
- The repository-creation identity is limited to the required GitHub operations. The conversational or coding agent does not receive deployment approval authority.
- Profile selection is deterministic and constrained to reviewed, immutable revisions. Unsupported requests fail clearly or enter an explicit exception path.
- Validation runs from a trusted platform-controlled source. Application-owned workflows, scripts, and agent instructions provide feedback but cannot authorize a merge or deployment by themselves.
- Generated applications receive their own identities and explicitly approved bindings. They do not inherit portal credentials or production data access.
- Previews run as separate container apps in the portal's Azure Container Apps environment. A shared environment is not a security boundary: verify workload isolation without sharing portal identities, secrets, or data access. Persistent deployments run in a separate environment. Preview expiry cannot delete or mutate a persistent deployment.
- Audit events record decisions, profile revisions, approvals, and delivery outcomes without copying sensitive conversation content into logs.

The first portal slice uses a public React SPA and a separate FastAPI resource registration. The API checks Entra v2 access tokens and pilot membership itself; absence or overage of group claims is denied. In Azure Container Apps, the frontend proxies same-origin API requests over HTTPS to the internal API. The API uses a managed identity for draft persistence in Fabric SQL. See [decision 0002](./decisions/0002-portal-pilot-stack-and-access.md) and [decision 0003](./decisions/0003-fabric-sql-database-for-portal-data.md).

## Profile model

Frontend, backend, design, and data profiles are independently versioned and combined only through an explicit compatibility catalogue. A profile version groups its manifest, copyable template, local feedback checks, and conformance tests as one reviewed unit. The PoC limits the catalogue to three [starter compositions](../platform/README.md#starter-compositions): browser-only, full-stack without storage, and full-stack with Fabric SQL. The data-backed composition uses an application schema in a shared database per environment; it does not share the portal database or confer access to corporate data.

The generated repository records the exact profile versions and source revisions used. Template tests copied to that repository are not the conformance suite and are not the trusted policy boundary. Profile updates are proposed and reviewed; they do not silently change existing applications.

## Delivery lifecycle

Repository creation, pull-request validation, preview deployment, and persistent publication are separate state transitions. Each transition must have explicit authorization, observable failure, and safe retry behavior. Provisioning should be idempotent so a retry does not create duplicate repositories or resources.

The preview lifecycle has a policy-defined expiry (24 hours by default for the proof of concept), with visible cleanup failures and retries. Persistent publication requires a separate approval, owner, operational expectations, and retirement path.

## Persistent deployment approval

An authorized IT administrator must approve a persistent deployment before it starts; this approval does not gate the temporary preview. The intended interaction is a Teams message card showing the project description, creator, estimated costs, requested lifetime or retirement date, and access to relevant project information, with actions to approve or reject. The detailed Teams integration and cost estimation remain open design decisions.

The approval workflow must authenticate and authorize the person responding, record the decision, and allow deployment only after approval. Rejection must not start a persistent deployment. An AI agent may assist with preparing or explaining the request, but cannot make the approval decision. Approval does not itself grant access to corporate resources, which require their own authorization.

## Implementation constraints

Technology and product choices that affect trust boundaries, data residency, identity, cost, or enforcement require a documented decision. Do not infer the final architecture from the archived prototype or create service boundaries solely to match directory names.
