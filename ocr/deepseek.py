from __future__ import annotations

import base64
import logging
from typing import Any, Dict

import httpx

from config import get_deepseek_settings
from ocr.base import (
    MalformedResponseError,
    MissingCredentialsError,
    OCRProvider,
    OCRProviderError,
    OCRResult,
    PageText,
)

logger = logging.getLogger(__name__)


class DeepseekOCRProvider(OCRProvider):
    """OCR provider using Deepseek API for text extraction.
    
    Prepares HTTP requests against Deepseek OCR endpoint.
    Reads API key and base URL from config.
    Gracefully handles missing credentials with informative logging.
    """

    def __init__(self) -> None:
        super().__init__(name="deepseek")
        self.settings = get_deepseek_settings()
        self.timeout = 60.0

    def extract_text(self, file_bytes: bytes, filename: str) -> OCRResult:
        """Extract OCR text per page using Deepseek API."""
        if not self.settings.api_key:
            msg = (
                "Deepseek API key not configured. "
                "Set DEEPSEEK_API_KEY environment variable."
            )
            logger.error(msg)
            raise MissingCredentialsError(msg)

        if not self.settings.base_url:
            msg = "Deepseek base URL not configured."
            logger.error(msg)
            raise MissingCredentialsError(msg)

        try:
            return self._make_ocr_request(file_bytes, filename)
        except httpx.TimeoutException as e:
            msg = f"Deepseek API request timed out for {filename}: {e}"
            logger.error(msg)
            raise OCRProviderError(msg) from e
        except httpx.HTTPError as e:
            msg = f"Deepseek API HTTP error for {filename}: {e}"
            logger.error(msg)
            raise OCRProviderError(msg) from e
        except Exception as e:
            msg = f"Unexpected error calling Deepseek API for {filename}: {e}"
            logger.exception(msg)
            raise OCRProviderError(msg) from e

    def _make_ocr_request(self, file_bytes: bytes, filename: str) -> OCRResult:
        """Prepare and execute the HTTP request to Deepseek OCR endpoint."""
        encoded_file = base64.b64encode(file_bytes).decode("utf-8")
        
        url = f"{self.settings.base_url}/v1/ocr/extract"
        headers = {
            "Authorization": f"Bearer {self.settings.api_key}",
            "Content-Type": "application/json",
        }
        
        payload = {
            "file": encoded_file,
            "filename": filename,
            "model": self.settings.model,
            "extract_per_page": True,
        }

        logger.info(
            f"Sending OCR request to Deepseek for {filename} "
            f"({len(file_bytes)} bytes)"
        )

        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            return self._parse_response(response.json(), filename)

    def _parse_response(self, response_data: Dict[str, Any], filename: str) -> OCRResult:
        """Parse the Deepseek API response into OCRResult."""
        if not isinstance(response_data, dict):
            raise MalformedResponseError(
                f"Expected dict response from Deepseek, got {type(response_data)}"
            )

        if "pages" not in response_data:
            raise MalformedResponseError(
                "Missing 'pages' field in Deepseek API response"
            )

        pages_data = response_data["pages"]
        if not isinstance(pages_data, list):
            raise MalformedResponseError(
                f"Expected list for 'pages', got {type(pages_data)}"
            )

        pages = []
        for page_data in pages_data:
            if not isinstance(page_data, dict):
                logger.warning(f"Skipping non-dict page entry: {page_data}")
                continue

            page_num = page_data.get("page_number")
            text = page_data.get("text", "")

            if page_num is None:
                logger.warning("Missing page_number in page data, skipping")
                continue

            page_metadata = {
                k: v
                for k, v in page_data.items()
                if k not in ("page_number", "text")
            }

            page_text = PageText(
                page_number=page_num,
                text=text,
                metadata=page_metadata,
            )
            pages.append(page_text)

        metadata = {
            k: v for k, v in response_data.items() if k != "pages"
        }

        logger.info(
            f"Successfully parsed Deepseek response for {filename}: "
            f"{len(pages)} pages"
        )

        return OCRResult(
            filename=filename,
            pages=pages,
            provider=self.name,
            metadata=metadata,
        )


__all__ = ["DeepseekOCRProvider"]
