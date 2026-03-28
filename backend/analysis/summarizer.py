"""Document summarization using Claude API."""

import anthropic
import structlog

from backend.config import settings

logger = structlog.get_logger()

_client = None


def _get_client() -> anthropic.AsyncAnthropic:
    global _client
    if _client is None:
        _client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    return _client


SUMMARIZE_PROMPT = """Summarize the following document in exactly 2 concise sentences.
Focus on: what it is, who is involved, and what the security implications are.

Document:
---
{text}
---

Two-sentence summary:"""


async def summarize(text: str) -> str:
    """Generate a 2-sentence summary of the given text using Claude.

    Args:
        text: Document text to summarize.

    Returns:
        A 2-sentence summary string.
    """
    if not text or len(text.strip()) < 30:
        return "Insufficient content to summarize."

    client = _get_client()
    truncated = text[:6000]

    try:
        response = await client.messages.create(
            model=settings.default_model,
            max_tokens=256,
            messages=[{"role": "user", "content": SUMMARIZE_PROMPT.format(text=truncated)}],
        )
        return response.content[0].text.strip()
    except Exception as e:
        logger.error("summarization_failed", error=str(e))
        return "Summarization failed due to an error."
