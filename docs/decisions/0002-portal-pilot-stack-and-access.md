# Decision 0002: Portal pilot stack and access

- **Status:** Accepted for the initial pilot
- **Decision:** Build the portal with React, TypeScript, and Vite, and its API with Python and FastAPI. Use separate single-tenant Microsoft Entra registrations for the browser and API. The browser uses MSAL authorization code flow with PKCE; the API validates delegated access tokens and requires the configured pilot security group.

## Context

The pilot needs a private employee workspace without coupling the portal's technology choices to the profiles that will govern generated applications. The browser is a public client and cannot keep a client secret. The API, not the browser, is responsible for access decisions.

## Consequences

- Node 22 or 24 and Python 3.12 or 3.13 are supported for local development. Dependency manifests and the frontend lockfile define the selected packages.
- The API validates the token signature, tenant, issuer, audience, version, authorized client, delegated scope, and pilot group. Missing group claims and group overage fail closed.
- Membership is evaluated from the access token; removing a user from the group does not invalidate already-issued tokens. Immediate revocation and group-overage resolution require a later design.
- The initial local frontend proxies API requests through Vite. Production hosting, HTTPS, routing, operational hardening, and deployment remain separate decisions.
- Project persistence and creation are not yet implemented. Generated application profiles are independent of this portal stack.
