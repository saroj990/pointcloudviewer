#!/bin/sh
set -e

cd /app

echo "Waiting for database..."
for i in $(seq 1 60); do
  if python -c "
import asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from app.config import settings
async def check():
    e = create_async_engine(settings.database_url)
    async with e.connect() as c:
        await c.execute(text('SELECT 1'))
    await e.dispose()
asyncio.run(check())
" 2>/dev/null; then
    break
  fi
  sleep 2
done

echo "Running migrations..."
alembic upgrade head

echo "Starting API..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2 --proxy-headers --forwarded-allow-ips='*'
