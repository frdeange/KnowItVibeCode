# Decision 0001: Monorepo and generated application boundaries

- **Status:** Accepted
- **Decision:** Keep the Build Studio portal, platform capabilities, infrastructure definitions, and documentation in one source monorepo. Create each generated application in its own GitHub repository and run it outside the portal's runtime boundary.

## Context

The prior project layout split related work across two local repositories and made the product structure difficult to explore. Build Studio needs one understandable home for its own components and standards, while generated applications need independent ownership, lifecycle, and delivery.

## Consequences

- Contributors can explore the product, its platform standards, and its infrastructure in one repository.
- A shared source repository does not imply shared permissions, identities, data, or runtime environments.
- Generated applications can evolve and be deployed independently of Build Studio.
- The portal, profiles, provisioning, validation, and hosting technologies remain separate decisions.
- The archived prototype is historical reference only; reuse requires review against current requirements.
