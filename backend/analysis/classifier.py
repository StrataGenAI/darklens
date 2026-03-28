"""Threat classification using Claude API with structured output."""

import hashlib
import json
import re
from typing import Any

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


CLASSIFICATION_PROMPT = """You are a cybersecurity threat intelligence analyst. Classify the following document scraped from the dark/deep web.

Respond with ONLY valid JSON matching this schema:
{
  "threat_type": "ransomware|data_leak|credential_dump|marketplace|exploit|phishing|malware|fraud|other",
  "severity": <1-10>,
  "entities": ["list of key entities mentioned"],
  "keywords": ["list of relevant keywords"],
  "language": "<ISO 639-1 code>",
  "summary": "<2-sentence summary>",
  "is_pii_present": <true|false>
}

Document text:
---
{text}
---"""


async def classify_document(text: str) -> dict[str, Any]:
    """Classify a single document using Claude API.

    Returns a dict with threat_type, severity, entities, keywords,
    language, summary, and is_pii_present.
    """
    if not text or len(text.strip()) < 20:
        return {
            "threat_type": "other",
            "severity": 1,
            "entities": [],
            "keywords": [],
            "language": "en",
            "summary": "Insufficient content for classification.",
            "is_pii_present": False,
        }

    client = _get_client()
    # Truncate to avoid token limits
    truncated = text[:8000]

    try:
        response = await client.messages.create(
            model=settings.default_model,
            max_tokens=1024,
            messages=[{"role": "user", "content": CLASSIFICATION_PROMPT.format(text=truncated)}],
        )

        raw = response.content[0].text
        # Extract JSON from the response
        json_match = re.search(r"\{[\s\S]*\}", raw)
        if json_match:
            result = json.loads(json_match.group())
            # Validate severity range
            result["severity"] = max(1, min(10, int(result.get("severity", 1))))
            return result

    except Exception as e:
        logger.error("classification_failed", error=str(e))

    return {
        "threat_type": "other",
        "severity": 1,
        "entities": [],
        "keywords": [],
        "language": "en",
        "summary": "Classification failed.",
        "is_pii_present": False,
    }


async def classify_batch(texts: list[str]) -> list[dict[str, Any]]:
    """Classify up to 10 documents in a batch.

    Groups texts into a single prompt for efficiency.
    """
    import asyncio

    # Process up to 10 at a time
    batch = texts[:10]
    results = await asyncio.gather(
        *[classify_document(text) for text in batch],
        return_exceptions=True,
    )

    classified = []
    for result in results:
        if isinstance(result, Exception):
            logger.error("batch_classification_error", error=str(result))
            classified.append({
                "threat_type": "other",
                "severity": 1,
                "entities": [],
                "keywords": [],
                "language": "en",
                "summary": "Classification error.",
                "is_pii_present": False,
            })
        else:
            classified.append(result)
    return classified


def redact_pii(text: str) -> str:
    """Hash/redact PII found in text (emails, IPs)."""
    from backend.parser.ner import EMAIL_PATTERN, IPV4_PATTERN

    def hash_match(match: re.Match) -> str:
        return f"[REDACTED:{hashlib.sha256(match.group().encode()).hexdigest()[:8]}]"

    text = EMAIL_PATTERN.sub(hash_match, text)
    text = IPV4_PATTERN.sub(hash_match, text)
    return text
