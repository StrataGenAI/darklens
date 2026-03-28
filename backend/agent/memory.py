"""Conversation memory management — load/save message history."""

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

from backend.models.db_models import Conversation, Message

logger = structlog.get_logger()

WINDOW_SIZE = 20  # Keep the last N messages in context


async def get_or_create_conversation(
    session: AsyncSession, session_id: str
) -> Conversation:
    """Get an existing conversation or create a new one."""
    result = await session.execute(
        select(Conversation).where(Conversation.session_id == session_id)
    )
    conversation = result.scalar_one_or_none()

    if conversation is None:
        conversation = Conversation(session_id=session_id, title="New Research Session")
        session.add(conversation)
        await session.flush()
        logger.info("conversation_created", session_id=session_id)

    return conversation


async def load_history(
    session: AsyncSession, conversation_id: int, limit: int = WINDOW_SIZE
) -> list[dict[str, str]]:
    """Load recent message history for a conversation.

    Returns list of {"role": ..., "content": ...} dicts suitable for Claude API.
    """
    result = await session.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.id.desc())
        .limit(limit)
    )
    messages = result.scalars().all()

    # Reverse to get chronological order
    history = [
        {"role": msg.role, "content": msg.content}
        for msg in reversed(messages)
    ]
    return history


async def save_message(
    session: AsyncSession,
    conversation_id: int,
    role: str,
    content: str,
    sources: Optional[dict] = None,
    tokens_used: Optional[int] = None,
) -> Message:
    """Save a message to the conversation history."""
    message = Message(
        conversation_id=conversation_id,
        role=role,
        content=content,
        sources=sources,
        tokens_used=tokens_used,
    )
    session.add(message)
    await session.flush()
    return message


async def update_conversation_title(
    session: AsyncSession,
    conversation_id: int,
    first_message: str,
) -> None:
    """Auto-generate a conversation title from the first message."""
    result = await session.execute(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    conversation = result.scalar_one_or_none()
    if conversation and conversation.title == "New Research Session":
        # Use first 60 chars of the first message as the title
        title = first_message[:60].strip()
        if len(first_message) > 60:
            title += "..."
        conversation.title = title
        await session.flush()
