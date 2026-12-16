FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app/portal/backend

RUN apt-get update \
    && apt-get install -y --no-install-recommends libltdl7 libkrb5-3 libgssapi-krb5-2 \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --system --uid 10001 --create-home app

COPY pyproject.toml ./
COPY vibeforge_api ./vibeforge_api
RUN pip install --no-cache-dir . && pip check

USER 10001
EXPOSE 8000
CMD ["uvicorn", "vibeforge_api.main:create_configured_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
