FROM node:24.23.0-bookworm-slim@sha256:f3690d9da7fcdea20facb2f14f08cbd0f6e442164d8b4bae44f11e850597b48f AS frontend
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN --mount=type=secret,id=npmrc,target=/root/.npmrc \
    npm ci --engine-strict --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM ghcr.io/astral-sh/uv:0.11.17@sha256:03bdc89bb9798628846e60c3a9ad19006c8c3c724ccd2985a33145c039a0577b AS uv

FROM python:3.13.18-alpine3.24@sha256:9ef1a599f863231c3d91e941389bfdc4a2d6070557243d54df1a4e57015b960e AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy
RUN apk add --no-cache --upgrade \
    "busybox=1.37.0-r32" "busybox-binsh=1.37.0-r32" "ssl_client=1.37.0-r32" \
    "libcrypto3=3.5.10-r0" "libssl3=3.5.10-r0" "sqlite-libs=3.54.1-r1" \
    "libgcc=15.2.0-r5" "libstdc++=15.2.0-r5" "krb5-libs=1.22.4-r0"
WORKDIR /app
COPY .python-version pyproject.toml uv.lock ./
RUN --mount=type=bind,from=uv,source=/uv,target=/bin/uv \
    --mount=type=secret,id=pip-conf,target=/etc/pip.conf \
    uv export --quiet --locked --offline --no-dev --no-emit-project --output-file /tmp/requirements.txt \
    && uv venv .venv \
    && python -m pip --python .venv/bin/python install --no-cache-dir --require-hashes -r /tmp/requirements.txt \
    && python -m pip uninstall --yes pip \
    && rm -r /usr/local/lib/python3.13/ensurepip /tmp/requirements.txt
COPY backend/ backend/
COPY --from=frontend /build/dist/ frontend/dist/
USER 10001:10001
RUN .venv/bin/python -c "import mssql_python"
EXPOSE 8000
CMD ["/app/.venv/bin/python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
