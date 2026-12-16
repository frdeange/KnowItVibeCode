# Platform

The platform defines how Build Studio selects, creates, and verifies generated applications. It is the trusted control plane for approved profiles, repository creation, and validation.

## Planned capabilities

- **Profiles:** independently versioned frontend, backend, design, and data recipes, with exact supported toolchain versions and verifiable requirements.
- **Combinations:** an explicit catalogue of compatible profiles and optional capabilities.
- **Generation:** creation of a separate application repository from an immutable, approved profile revision.
- **Validation:** checks run from a trusted source that the generated repository cannot weaken by editing its own workflow or instructions.
- **Provisioning:** narrowly scoped integration with GitHub and approved runtime environments.

Files copied into a generated repository may provide developer feedback, but they are not the enforcement boundary. The platform must record which profile revisions were applied and reject unsupported or unverified combinations rather than silently choosing alternatives.

## Starter compositions

| Composition | Status | Select when | Runtime |
| --- | --- | --- | --- |
| [`static-web@1`](./static-web.json) | Approved for the PoC | Everything runs in the browser, with no secrets, application backend, or shared data. | React/Vite and CSS tokens, served by unprivileged Nginx. |
| [`internal-web@1`](./internal-web.json) | Approved for the PoC | Server-side logic is required but the app does not own persistent data. | React/Vite, CSS tokens and Python/FastAPI. |
| [`internal-web-sql@1`](./internal-web-sql.json) | Candidate | The app needs shared or durable data of its own. | The full-stack starter plus a schema in Fabric SQL Database. |

Request platform review if none fits or a corporate data source needs to be authorized. The SQL profile does not grant access to existing corporate data. Preview and persistent data use separate shared databases; neither is the portal database. The platform owns schema provisioning and cleanup, and the application's identity is scoped to its own schema.

The base at `templates/internal-web` remains runnable on its own. The static and SQL directories contain only variant-specific files. Assemble a composition from the tracked files in the platform checkout into a new directory, then run its README checks:

```text
python platform/assemble_starter.py static-web@1 ./review-static
python platform/check_profile.py ./review-static --composition static-web@1
python platform/assemble_starter.py internal-web-sql@1 ./review-sql
python platform/check_profile.py ./review-sql --composition internal-web-sql@1
```

The checker verifies exact direct dependency pins against both manifests and lockfiles, runtime/tool versions, container image digests, and required CSS features. The local assembler is not an authorized bootstrap workflow.

The two no-database compositions are approved for the PoC; SQL remains a candidate pending the Fabric isolation and preview-cleanup test. Approval does not implement bootstrap, connect the compositions to the portal, or authorize deployment. Add a directory when it contains a concrete implementation, contract, or tested profile; avoid placeholder services and unversioned templates.
