"""WebSocket chat endpoint with streaming AI responses."""

import asyncio
import json
import time

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import structlog

from backend.agent.memory import (
    get_or_create_conversation,
    load_history,
    save_message,
    update_conversation_title,
)
from backend.agent.orchestrator import run_streaming
from backend.config import settings
from backend.storage.database import async_session_factory

logger = structlog.get_logger()
router = APIRouter()

# Track rate limits per session: {session_id: [timestamps]}
_session_message_times: dict[str, list[float]] = {}
RATE_LIMIT_MESSAGES = 10
RATE_LIMIT_WINDOW = 60  # seconds


def _check_rate_limit(session_id: str) -> bool:
    """Check if the session has exceeded the message rate limit."""
    now = time.monotonic()
    times = _session_message_times.get(session_id, [])
    # Remove old timestamps outside the window
    times = [t for t in times if now - t < RATE_LIMIT_WINDOW]
    _session_message_times[session_id] = times

    if len(times) >= RATE_LIMIT_MESSAGES:
        return False
    times.append(now)
    return True


@router.websocket("/ws/chat/{session_id}")
async def chat_websocket(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for real-time chat with the DarkLens agent.

    Protocol:
      Client sends: {"content": "user message"}
      Server sends: {"type": "token"|"source"|"status"|"end"|"error", "data": ...}
    """
    await websocket.accept()
    logger.info("ws_connected", session_id=session_id)

    try:
        while True:
            # Receive message from client
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "data": "Invalid JSON"})
                continue

            content = msg.get("content", "").strip()
            if not content:
                await websocket.send_json({"type": "error", "data": "Empty message"})
                continue

            # Rate limit check
            if not _check_rate_limit(session_id):
                await websocket.send_json({
                    "type": "error",
                    "data": f"Rate limit exceeded. Max {RATE_LIMIT_MESSAGES} messages per minute.",
                })
                continue

            # Process message
            async with async_session_factory() as db:
                # Get or create conversation
                conversation = await get_or_create_conversation(db, session_id)

                # Save user message
                await save_message(db, conversation.id, "user", content)

                # Load conversation history
                history = await load_history(db, conversation.id)

                # Auto-title on first message
                if len(history) <= 1:
                    await update_conversation_title(db, conversation.id, content)

                await db.commit()

            # Stream agent response
            full_response = ""
            sources_data = None

            try:
                async for chunk in run_streaming(
                    query=content,
                    session_id=session_id,
                    messages=history,
                ):
                    await websocket.send_json(chunk)

                    if chunk["type"] == "token":
                        full_response += chunk["data"]
                    elif chunk["type"] == "sources":
                        sources_data = chunk["data"]

            except Exception as e:
                logger.error("agent_error", session_id=session_id, error=str(e))
                await websocket.send_json({
                    "type": "error",
                    "data": "An error occurred while processing your request.",
                })
                await websocket.send_json({"type": "end", "data": None})
                continue

            # Save assistant response
            if full_response:
                async with async_session_factory() as db:
                    conversation = await get_or_create_conversation(db, session_id)
                    await save_message(
                        db,
                        conversation.id,
                        "assistant",
                        full_response,
                        sources={"citations": sources_data} if sources_data else None,
                    )
                    await db.commit()

    except WebSocketDisconnect:
        logger.info("ws_disconnected", session_id=session_id)
    except Exception as e:
        logger.error("ws_error", session_id=session_id, error=str(e))
        try:
            await websocket.close(code=1011)
        except Exception:
            pass
