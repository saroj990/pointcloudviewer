#!/bin/sh
set -e

cd /app

echo "Starting Celery worker..."
exec /opt/conda/bin/python -m celery -A app.worker.celery_app worker \
  --loglevel=INFO \
  --concurrency="${WORKER_CONCURRENCY:-1}" \
  --max-tasks-per-child=5
