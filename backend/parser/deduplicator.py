"""SimHash-based deduplication for crawled content."""

from simhash import Simhash
import structlog

logger = structlog.get_logger()

# In-memory fingerprint store (in production, use Redis or DB)
_fingerprints: dict[int, str] = {}  # hash -> url

SIMILARITY_THRESHOLD = 3  # Hamming distance threshold for near-duplicates


def compute_simhash(text: str) -> int:
    """Compute the SimHash fingerprint for a text document."""
    return Simhash(text).value


def hamming_distance(hash1: int, hash2: int) -> int:
    """Calculate the Hamming distance between two SimHash values."""
    x = hash1 ^ hash2
    distance = 0
    while x:
        distance += 1
        x &= x - 1
    return distance


def is_duplicate(text: str, url: str) -> bool:
    """Check if the text is a near-duplicate of any previously seen document.

    Args:
        text: Document text to check.
        url: URL of the document (for logging).

    Returns:
        True if the document is a near-duplicate.
    """
    if not text or len(text) < 50:
        return False

    new_hash = compute_simhash(text)

    for existing_hash, existing_url in _fingerprints.items():
        distance = hamming_distance(new_hash, existing_hash)
        if distance <= SIMILARITY_THRESHOLD:
            logger.info(
                "duplicate_detected",
                new_url=url,
                existing_url=existing_url,
                hamming_distance=distance,
            )
            return True

    # Store the new fingerprint
    _fingerprints[new_hash] = url
    return False


def clear_fingerprints() -> None:
    """Clear the fingerprint store."""
    _fingerprints.clear()


def get_fingerprint_count() -> int:
    """Return the number of stored fingerprints."""
    return len(_fingerprints)
