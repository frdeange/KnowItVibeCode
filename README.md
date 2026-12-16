# KnowIt Build Studio

KnowIt Build Studio helps employees turn a business challenge into an application through a guided AI-assisted workflow. The platform captures a confirmed brief, selects approved technology profiles, creates a separate application repository, and validates the result against organization standards.

This repository is the source for Build Studio itself: its portal, platform capabilities, infrastructure definitions, and documentation. Applications created by Build Studio belong in their own GitHub repositories and runtime environments.

## Repository map

| Path | Purpose |
| --- | --- |
| [`portal/`](./portal/README.md) | The user and reviewer experience |
| [`platform/`](./platform/README.md) | Application profiles, generation, and trusted validation |
| [`infra/`](./infra/README.md) | Runtime environments and infrastructure boundaries |
| [`docs/`](./docs/product.md) | Product, architecture, development guidance, and decisions |
| [`OLD/`](./OLD/) | Archived prototype; reference only, not the current specification |
| [`.github/`](./.github/) | Issue forms and the proposed label catalogue |

## Current stage

The first portal slice uses React and FastAPI with Microsoft Entra ID pilot access. Azure Container Apps is the proof-of-concept hosting platform, but deployment and application profiles are not implemented yet. Use `VibeForge` as the project name when naming Azure and Entra resources. Do not treat archived prototype code or local-only artifacts as the implementation baseline.

The proof of concept assumes generated application repositories are public, while the conversation and unconfirmed drafts remain private. Only content explicitly reviewed and confirmed for publication may be sent to a generated repository. Preview deployments are temporary and isolated; persistent deployments require a separate approval and runtime boundary.

## Start here

1. Read the [product definition](./docs/product.md) and [architecture](./docs/architecture.md).
2. Review [development conventions](./docs/development.md) before proposing changes.
3. Use the issue forms in [`.github/ISSUE_TEMPLATE/`](./.github/ISSUE_TEMPLATE/) to capture work and decisions.

See the [development guide](./docs/development.md) for local portal commands. No deployment command is defined yet.
