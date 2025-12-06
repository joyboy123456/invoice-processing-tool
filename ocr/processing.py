from __future__ import annotations

import logging

from ocr.base import OCRProvider, OCRProviderError, OCRResult
from ocr.utils import simple_text_extraction

logger = logging.getLogger(__name__)


def extract_with_fallback(
    provider: OCRProvider,
    file_bytes: bytes,
    filename: str,
) -> OCRResult:
    """Attempt OCR extraction with the given provider, falling back to simple extraction on errors."""
    try:
        return provider.extract_text(file_bytes, filename)
    except OCRProviderError as exc:
        logger.warning(
            "OCR provider %s failed for %s: %s. Falling back to simple extraction.",
            provider.name,
            filename,
            exc,
        )
        return _simple_extraction_as_ocr_result(
            file_bytes,
            filename,
            provider_name=provider.name,
            fallback_reason=str(exc),
        )
    except Exception as exc:
        logger.exception(
            "Unexpected error with OCR provider %s for %s: %s. Falling back.",
            provider.name,
            filename,
            exc,
        )
        return _simple_extraction_as_ocr_result(
            file_bytes,
            filename,
            provider_name=provider.name,
            fallback_reason=str(exc),
        )


def _simple_extraction_as_ocr_result(
    file_bytes: bytes,
    filename: str,
    *,
    provider_name: str,
    fallback_reason: str | None = None,
) -> OCRResult:
    """Use the simple fallback text extraction and package it as an OCRResult."""
    pages = simple_text_extraction(file_bytes, filename)
    metadata = {
        "fallback": True,
        "reason": fallback_reason or "unknown",
        "original_provider": provider_name,
    }

    return OCRResult(
        filename=filename,
        pages=pages,
        provider="fallback",
        metadata=metadata,
    )


__all__ = ["extract_with_fallback"]
