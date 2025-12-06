from __future__ import annotations

import io
import logging
import mimetypes
from typing import Dict, List

from PIL import Image, UnidentifiedImageError
from PyPDF2 import PdfReader

from ocr.base import PageText

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg"}


def get_file_extension(filename: str) -> str:
    """Return the lowercase file extension without leading dot."""
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


def is_pdf(filename: str) -> bool:
    """Determine if a filename represents a PDF document."""
    return get_file_extension(filename) == "pdf"


def is_image(filename: str) -> bool:
    """Determine if a filename represents an image file."""
    return get_file_extension(filename) in {"png", "jpg", "jpeg"}


def guess_mimetype(filename: str) -> str:
    """Best effort guess for the file mimetype."""
    mimetype, _ = mimetypes.guess_type(filename)
    return mimetype or "application/octet-stream"


def extract_pdf_text_simple(file_bytes: bytes) -> List[PageText]:
    """Extract text from a PDF using PyPDF2 as a fallback OCR method."""
    pdf_buffer = io.BytesIO(file_bytes)
    reader = PdfReader(pdf_buffer)

    pages: List[PageText] = []
    for page_number, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
        except Exception as exc:  # PyPDF2 can fail on malformed pages
            logger.warning("Failed to extract text from PDF page %s: %s", page_number, exc)
            text = ""

        metadata: Dict[str, float | int | str] = {
            "width": float(page.mediabox.width),
            "height": float(page.mediabox.height),
            "rotation": float(page.get("/Rotate", 0) or 0),
            "fallback_method": "pypdf2",
        }

        pages.append(
            PageText(
                page_number=page_number,
                text=text.strip(),
                metadata=metadata,
            )
        )

    return pages


def extract_image_metadata(file_bytes: bytes) -> Dict[str, int | str]:
    """Retrieve basic metadata from an image using Pillow."""
    image_bytes = io.BytesIO(file_bytes)
    metadata: Dict[str, int | str] = {"fallback_method": "pillow"}

    try:
        with Image.open(image_bytes) as img:
            metadata.update(
                {
                    "format": img.format or "unknown",
                    "mode": img.mode,
                    "width": img.width,
                    "height": img.height,
                }
            )
    except UnidentifiedImageError as exc:
        logger.warning("Unable to read image metadata: %s", exc)
        metadata["error"] = "unidentified_image"
    except Exception as exc:  # Pillow may raise OSError for bad files
        logger.warning("Unexpected error reading image metadata: %s", exc)
        metadata["error"] = "image_metadata_error"

    return metadata


def simple_text_extraction(file_bytes: bytes, filename: str) -> List[PageText]:
    """Fallback text extraction when OCR provider is unavailable."""
    if is_pdf(filename):
        return extract_pdf_text_simple(file_bytes)

    if is_image(filename):
        metadata = extract_image_metadata(file_bytes)
        return [
            PageText(
                page_number=1,
                text="",  # Without OCR, only metadata is available
                metadata=metadata,
            )
        ]

    # For unsupported file types, make a best effort by decoding bytes
    decoded_text = file_bytes.decode("utf-8", errors="replace")
    return [
        PageText(
            page_number=1,
            text=decoded_text,
            metadata={"fallback_method": "utf-8-decode"},
        )
    ]


__all__ = [
    "ALLOWED_EXTENSIONS",
    "extract_image_metadata",
    "extract_pdf_text_simple",
    "get_file_extension",
    "guess_mimetype",
    "is_image",
    "is_pdf",
    "simple_text_extraction",
]
