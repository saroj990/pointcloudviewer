import json
from uuid import UUID

import redis.asyncio as aioredis
import redis as sync_redis

from app.config import settings


def _channel(job_id: UUID) -> str:
    return f"{settings.progress_channel_prefix}{job_id}"


class ProgressPublisher:
    def __init__(self, client: sync_redis.Redis | None = None):
        self._client = client or sync_redis.from_url(settings.redis_url, decode_responses=True)

    def publish(self, job_id: UUID, payload: dict) -> None:
        self._client.publish(_channel(job_id), json.dumps(payload))

    def set_status_cache(self, job_id: UUID, payload: dict, ttl: int = 86400) -> None:
        key = f"job:status:{job_id}"
        self._client.setex(key, ttl, json.dumps(payload))


class AsyncProgressSubscriber:
    def __init__(self):
        self._redis: aioredis.Redis | None = None

    async def connect(self) -> aioredis.Redis:
        if self._redis is None:
            self._redis = aioredis.from_url(settings.redis_url, decode_responses=True)
        return self._redis

    async def subscribe(self, job_id: UUID):
        redis = await self.connect()
        pubsub = redis.pubsub()
        await pubsub.subscribe(_channel(job_id))
        return pubsub

    async def get_cached_status(self, job_id: UUID) -> dict | None:
        redis = await self.connect()
        raw = await redis.get(f"job:status:{job_id}")
        if raw:
            return json.loads(raw)
        return None
