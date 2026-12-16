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
| [`.github/`](./.github/) | Issue forms and the label catalogue |

## Current stage

The first portal slice uses React and FastAPI with Microsoft Entra ID pilot access. The portal runs on Azure Container Apps and stores private project drafts in a transactional Fabric SQL Database. The conversational intake, catalog search, automated repository generation, previews, and persistent publication are not part of this deployment.

The proof of concept assumes generated application repositories are public, while the conversation and unconfirmed drafts remain private. Only content explicitly reviewed and confirmed for publication may be sent to a generated repository. Preview deployments are temporary and isolated; persistent deployments require a separate approval and runtime boundary.

## Start here

1. Read the [product definition](./docs/product.md) and [architecture](./docs/architecture.md).
2. Review [development conventions](./docs/development.md) before proposing changes.
3. Use the issue forms in [`.github/ISSUE_TEMPLATE/`](./.github/ISSUE_TEMPLATE/) to capture work and decisions.

See the [development guide](./docs/development.md) for local portal commands and [infrastructure](./infra/README.md) for deployment boundaries.
