"""OCR processing for images and screenshots using Tesseract."""

from io import BytesIO
from typing import Optional

from PIL import Image, ImageFilter, ImageEnhance
import pytesseract
import structlog

logger = structlog.get_logger()


def preprocess_image(image: Image.Image) -> Image.Image:
    """Preprocess image for better OCR accuracy."""
    # Convert to grayscale
    img = image.convert("L")
    # Increase contrast
    enhancer = ImageEnhance.Contrast(img)
    img = enhancer.enhance(2.0)
    # Sharpen
    img = img.filter(ImageFilter.SHARPEN)
    # Binarize
    img = img.point(lambda x: 0 if x < 128 else 255, "1")
    return img


def extract_text_from_image(
    image_data: bytes,
    language: str = "eng",
) -> Optional[str]:
    """Extract text from an image using Tesseract OCR.

    Args:
        image_data: Raw image bytes (PNG, JPG, etc.).
        language: Tesseract language code.

    Returns:
        Extracted text or None on failure.
    """
    try:
        image = Image.open(BytesIO(image_data))
        processed = preprocess_image(image)
        text = pytesseract.image_to_string(
            processed,
            lang=language,
            config="--psm 6",  # Assume uniform block of text
        )
        return text.strip() if text.strip() else None
    except Exception as e:
        logger.error("ocr_failed", error=str(e))
        return None


def extract_text_from_file(file_path: str, language: str = "eng") -> Optional[str]:
    """Extract text from an image file on disk."""
    try:
        with open(file_path, "rb") as f:
            return extract_text_from_image(f.read(), language)
    except FileNotFoundError:
        logger.error("ocr_file_not_found", path=file_path)
        return None
