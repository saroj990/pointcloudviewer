import asyncio
import json
from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.services.progress import AsyncProgressSubscriber

router = APIRouter()


@router.websocket("/ws/jobs/{job_id}")
async def job_progress_ws(websocket: WebSocket, job_id: UUID):
    await websocket.accept()
    subscriber = AsyncProgressSubscriber()

    cached = await subscriber.get_cached_status(job_id)
    if cached:
        await websocket.send_json(cached)

    pubsub = await subscriber.subscribe(job_id)

    try:
        while True:
            message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
            if message and message.get("type") == "message":
                data = message.get("data")
                if isinstance(data, str):
                    await websocket.send_text(data)
                else:
                    await websocket.send_json(data)
            try:
                client_msg = await asyncio.wait_for(websocket.receive_text(), timeout=0.05)
                if client_msg == "ping":
                    await websocket.send_text("pong")
            except asyncio.TimeoutError:
                pass
    except WebSocketDisconnect:
        pass
    finally:
        await pubsub.unsubscribe()
        await pubsub.close()
