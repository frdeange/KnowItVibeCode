# Internal web application starter

This runnable example is the `internal-web@1` composition: `react-spa@1`, `fastapi-api@1`, `css-tokens@1`, and `no-database@1`. It uses React 19.2, TypeScript 6.0 and Vite 8 with a Python 3.13 / FastAPI API. Styling uses native CSS custom properties, with light/dark themes and visible keyboard focus. No database or credentials are required. The home page lets you verify the browser-to-API connection. This composition is approved for the PoC; repository bootstrap and deployment remain separate steps.

## Run and check locally

Use the exact Python and Node versions in `.python-version` and `.node-version`, plus `uv 0.11.17`.

From the template root:

```text
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked pytest
npm --prefix frontend ci --engine-strict
npm --prefix frontend run lint
npm --prefix frontend test
npm --prefix frontend run build
uv run --locked uvicorn backend.main:app
```

Open `http://127.0.0.1:8000` and select **Check connection**. For frontend development run `npm --prefix frontend run dev` in another terminal. Vite proxies `/api` to the local backend. Rebuild the frontend to serve the new output via FastAPI.

### Corporate package proxy

Use the organization-approved proxy or package mirror. npm can use the configured registry with this lockfile; it retains integrity hashes without fixing package download URLs. Do not put organizational registry addresses or credentials in the template.

If `uv` cannot access the locked PyPI URLs and pip is configured with an approved mirror, export the locked dependencies and install them with pip instead. On Windows, from the template root using Python 3.13 as pinned above:

```powershell
uv export --locked --no-emit-project --output-file "$env:TEMP\knowit-locked-requirements.txt"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r "$env:TEMP\knowit-locked-requirements.txt"
.\.venv\Scripts\python.exe -m pytest
```

In that environment run the other Python tools with `.venv`'s Python directly instead of `uv run`, which could attempt to synchronize through the original URLs.

## Container

From this directory, with Docker or Podman (replace `docker` with `podman` if installed):

```text
docker build --tag knowit-web:local .
docker run --rm --publish 127.0.0.1:8000:8000 knowit-web:local
```

The final image uses Python on Alpine, with no Node runtime or pip. It serves the compiled UI and `/api/health` as a non-root user. Alpine's package repositories can retire an exact package revision even when the base image digest is unchanged. If a pinned revision is no longer available, review its replacement, rebuild, and scan the resulting image.

For a network that requires corporate package mirrors, pass the approved npm and pip configuration files to BuildKit as secrets instead of copying them into the build context:

```text
docker build --secret id=npmrc,src=PATH_TO_NPM_CONFIG --secret id=pip-conf,src=PATH_TO_PIP_CONFIG --tag knowit-web:local .
```

Both secrets are optional. The image build verifies the hashes exported from `uv.lock` even when pip downloads packages from a mirror.

## Repository checks

The included Actions workflow checks formatting, lint, typing, tests, build, secrets and dependencies. Trivy also checks the container image. Severe results or tool failures fail CI; lower severity vulnerabilities remain visible in the report. An independently administered required merge gate and deployment scan must be configured by the platform team when provisioning the repository; this workflow alone is not that gate.

Dependabot proposes dependency changes; it does not authorize them. Configure `.github/CODEOWNERS` with the actual team during provisioning. Platform changes (including new major versions or modifications to CI and deployment settings) require the platform team's review.
