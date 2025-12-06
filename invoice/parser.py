"""Invoice parsing module using LLM responses."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any, Dict, Optional

from pydantic import ValidationError

from llm.client import ChatCompletionClient, LLMClientError
from llm.prompts import build_invoice_prompt
from .models import InvoiceExtraction

logger = logging.getLogger(__name__)


class InvoiceParserError(Exception):
    """Base class for invoice parsing errors."""

    pass


class JSONExtractionError(InvoiceParserError):
    """Raised when JSON cannot be extracted from LLM response."""

    pass


class JSONValidationError(InvoiceParserError):
    """Raised when extracted JSON fails validation."""

    pass


@dataclass
class ParserResult:
    """Container for parser result and metadata."""

    extraction: InvoiceExtraction
    raw_json: Dict[str, Any]
    raw_response: str


class InvoiceParser:
    """Parse invoice OCR text using an LLM client and structured schema."""

    def __init__(self, client: ChatCompletionClient):
        self.client = client

    def parse(self, ocr_text: str) -> ParserResult:
        """Parse OCR text into structured invoice data."""

        messages = build_invoice_prompt(ocr_text)

        logger.debug("Dispatching invoice parsing request via LLM client")

        try:
            response_text = self.client.create_completion(messages)
        except LLMClientError as exc:
            logger.error("LLM client error: %s", exc)
            raise InvoiceParserError(f"LLM client failed to process invoice: {exc}") from exc

        json_text = extract_json_object(response_text)
        if not json_text:
            raise JSONExtractionError(
                "Unable to find JSON object in LLM response."
            )

        try:
            data = json.loads(json_text)
        except json.JSONDecodeError as exc:
            logger.error("Failed to decode JSON from LLM response: %s", exc)
            raise JSONExtractionError(
                "Extracted text is not valid JSON"
            ) from exc

        logger.debug("Decoded JSON from LLM response: %s", data)

        try:
            extraction = InvoiceExtraction.parse_obj(data)
        except ValidationError as exc:
            logger.error("Validation error: %s", exc)
            raise JSONValidationError(
                f"Extracted JSON failed validation: {exc}"
            ) from exc

        return ParserResult(extraction=extraction, raw_json=data, raw_response=response_text)


def extract_json_object(text: str) -> Optional[str]:
    """Extract the first JSON object from arbitrary text.

    This function walks the string character by character while keeping track of
    string literals and escaped characters to avoid prematurely terminating when
    braces appear inside quoted strings. It returns the first top-level JSON
    object found in the text or ``None`` if no object can be located.
    """

    depth = 0
    start: Optional[int] = None
    in_string = False
    escape = False

    for idx, char in enumerate(text):
        if char == "\\" and in_string:
            escape = not escape
            continue

        if char == '"' and not escape:
            in_string = not in_string
            continue

        if in_string:
            escape = False
            continue

        if char == "{":
            if depth == 0:
                start = idx
            depth += 1
        elif char == "}":
            if depth == 0:
                continue
            depth -= 1
            if depth == 0 and start is not None:
                return text[start : idx + 1]

        escape = False

    return None
