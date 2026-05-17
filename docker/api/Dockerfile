FROM python:3.12-slim-bookworm AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY backend/pyproject.toml /app/pyproject.toml
RUN pip install --upgrade pip && pip install .

COPY backend /app
COPY docker/api/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

RUN groupadd -r app && useradd -r -g app -u 1000 app \
    && mkdir -p /storage/uploads /storage/processed /storage/tiles /storage/metadata /storage/logs \
    && chown -R app:app /app /storage

USER app
ENV PYTHONPATH=/app

EXPOSE 8000
ENTRYPOINT ["/entrypoint.sh"]
