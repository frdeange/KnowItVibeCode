# Platform

The platform defines how Build Studio selects, creates, and verifies generated applications. It is the trusted control plane for approved profiles, repository creation, and validation.

## Planned capabilities

- **Profiles:** independently versioned frontend, backend, design, and data recipes, with exact supported toolchain versions and verifiable requirements.
- **Combinations:** an explicit catalogue of compatible profiles and optional capabilities.
- **Generation:** creation of a separate application repository from an immutable, approved profile revision.
- **Validation:** checks run from a trusted source that the generated repository cannot weaken by editing its own workflow or instructions.
- **Provisioning:** narrowly scoped integration with GitHub and approved runtime environments.

Files copied into a generated repository may provide developer feedback, but they are not the enforcement boundary. The platform must record which profile revisions were applied and reject unsupported or unverified combinations rather than silently choosing alternatives.

The `internal-web@1` composition currently references candidate profiles `react-spa@1`, `fastapi-api@1`, `css-tokens@1`, and `no-database@1`. Their versions and requirements are based on the existing starter; the checker verifies exact direct dependency pins against both manifests and lockfiles, runtime/tool versions, container image digests, and required CSS features.

These are candidates, not approved profiles, and are not wired to the active portal. Review the starter and its conformance checks before approval or adding it to the factory's approved profile catalog. Add a directory when it contains a concrete implementation, contract, or tested profile; avoid placeholder services and unversioned templates.
