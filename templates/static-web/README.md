# Browser-only application starter

`static-web@1` is approved for the PoC for applications that run in the browser and need neither server-side logic nor shared persistence. The production container serves the compiled SPA on port 8080. It has no application API and requires no credentials. Repository bootstrap and deployment remain separate steps.

Use the exact Node version in `.node-version`:

```text
npm --prefix frontend ci --engine-strict
npm --prefix frontend run lint
npm --prefix frontend test
npm --prefix frontend run build
npm --prefix frontend run dev
```

To run the production image locally with Podman:

```text
podman build --tag static-web:local .
podman run --rm --publish 127.0.0.1:8080:8080 static-web:local
```

Do not put credentials or privileged integrations into browser code or build variables. The application workflow provides developer feedback, not platform approval.
