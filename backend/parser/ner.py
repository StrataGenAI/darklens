"""Named Entity Recognition — extracts emails, IPs, crypto addresses, and spaCy entities."""

import re
from typing import Any

import structlog

logger = structlog.get_logger()

# ── Regex patterns ──────────────────────────────────────────────────

EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
IPV4_PATTERN = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
IPV6_PATTERN = re.compile(r"\b(?:[0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}\b")
BTC_PATTERN = re.compile(r"\b[13][a-km-zA-HJ-NP-Z1-9]{25,34}\b")
ETH_PATTERN = re.compile(r"\b0x[a-fA-F0-9]{40}\b")
ONION_PATTERN = re.compile(r"\b[a-z2-7]{16,56}\.onion\b")

# spaCy model loaded lazily
_nlp = None


def _get_nlp():
    """Lazy-load the spaCy model."""
    global _nlp
    if _nlp is None:
        import spacy
        try:
            _nlp = spacy.load("en_core_web_sm")
        except OSError:
            logger.warning("spacy_model_not_found", model="en_core_web_sm")
            _nlp = spacy.blank("en")
    return _nlp


def extract_entities(text: str) -> dict[str, Any]:
    """Extract named entities from text using regex patterns and spaCy.

    Returns:
        Dict with keys: emails, ips, btc_addresses, eth_addresses, onion_domains,
                        persons, organizations, locations
    """
    result: dict[str, list[str]] = {
        "emails": [],
        "ips": [],
        "btc_addresses": [],
        "eth_addresses": [],
        "onion_domains": [],
        "persons": [],
        "organizations": [],
        "locations": [],
    }

    if not text:
        return result

    # Regex-based extraction
    result["emails"] = list(set(EMAIL_PATTERN.findall(text)))
    ipv4 = set(IPV4_PATTERN.findall(text))
    ipv6 = set(IPV6_PATTERN.findall(text))
    result["ips"] = list(ipv4 | ipv6)
    result["btc_addresses"] = list(set(BTC_PATTERN.findall(text)))
    result["eth_addresses"] = list(set(ETH_PATTERN.findall(text)))
    result["onion_domains"] = list(set(ONION_PATTERN.findall(text)))

    # spaCy NER
    try:
        nlp = _get_nlp()
        # Process only the first 100K characters to avoid memory issues
        doc = nlp(text[:100000])
        for ent in doc.ents:
            if ent.label_ == "PERSON":
                result["persons"].append(ent.text)
            elif ent.label_ == "ORG":
                result["organizations"].append(ent.text)
            elif ent.label_ in ("GPE", "LOC"):
                result["locations"].append(ent.text)

        # Deduplicate
        result["persons"] = list(set(result["persons"]))
        result["organizations"] = list(set(result["organizations"]))
        result["locations"] = list(set(result["locations"]))
    except Exception as e:
        logger.error("spacy_ner_failed", error=str(e))

    return result


def flatten_entities(entities: dict[str, list[str]]) -> list[str]:
    """Flatten an entity dict into a single deduplicated list of strings."""
    flat: list[str] = []
    for category, items in entities.items():
        for item in items:
            flat.append(f"{category}:{item}")
    return flat
