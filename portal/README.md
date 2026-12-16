# Portal

The portal is the employee-facing Build Studio experience. It captures a challenge, helps the employee refine it into a structured brief, and shows the progress and results of governed application creation.

## Responsibilities

- Require Microsoft Entra ID sign-in and authorization for portal pages and APIs.
- Guide the employee and reviewers through the application request.
- Keep draft conversation and unconfirmed content private.
- Present a clear confirmation boundary before content is sent to a generated repository.
- Show validation, preview, approval, and publication status without presenting failed or unavailable actions as successful.
- Apply authorization, privacy, quota, and audit requirements defined by the platform.

The portal does not grant deployment privileges to the conversational agent, select unsupported technology, or host generated applications as part of its own runtime.

The proof of concept uses the `VibeForge Portal Pilot` Entra security group to define who may access the portal. Set `VIBEFORGE_PORTAL_PILOT_GROUP_ID` in the local `.env` to its object ID.

The initial pilot consists of a React/TypeScript frontend and a Python/FastAPI API. The frontend signs in with MSAL; the API independently validates the delegated token and pilot group claim. See [the development guide](../docs/development.md) and [the pilot decision](../docs/decisions/0002-portal-pilot-stack-and-access.md).

Pilot members can create and list their own private drafts. The deployed API connects to Fabric SQL using its managed identity; draft ownership comes from the validated Entra token. The challenge agent, corporate integrations, and generated-app previews are not implemented in the current portal.
