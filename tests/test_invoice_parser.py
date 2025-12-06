"""Tests for the invoice parser module."""

from decimal import Decimal

import pytest

from invoice.parser import (
    InvoiceParser,
    JSONExtractionError,
    JSONValidationError,
    extract_json_object,
)
from invoice.models import InvoiceExtraction


class FakeLLMClient:
    """Fake LLM client for testing."""

    def __init__(self, response_text: str):
        self.response_text = response_text
        self.messages = None

    def create_completion(self, messages, *args, **kwargs):
        """Return predefined response text."""
        self.messages = messages
        return self.response_text


def test_extract_json_object_returns_first_object():
    """It should extract the first JSON object from text."""

    text = 'Some text {"key": "value"} more text {"other": 1}'
    result = extract_json_object(text)
    assert result == '{"key": "value"}'


def test_invoice_parser_successful_response():
    """Parser should return structured data from valid JSON response."""

    ocr_text = "供应商：上海科技有限公司 发票号 12345 总金额 110.00"
    llm_response = (
        "Here is the result:\n````json\n"
        '{"vendor": {"name": "上海科技有限公司", "address": "", "tax_id": ""}, '
        '"invoice_number": "12345", "invoice_date": "2024-05-01", "currency": "CNY", '
        '"subtotal": "100.00", "tax": "10.00", "total": "110.00", "items": ['
        '{"description": "技术服务费", "quantity": "1", "unit_price": "100.00", "line_total": "100.00"}'
        '], "notes": ""}\n````\nThanks!'
    )

    parser = InvoiceParser(client=FakeLLMClient(llm_response))
    result = parser.parse(ocr_text)

    assert isinstance(result.extraction, InvoiceExtraction)
    assert result.extraction.vendor.name == "上海科技有限公司"
    assert result.extraction.total == Decimal("110.00")
    assert result.extraction.items[0].line_total == Decimal("100.00")


def test_invoice_parser_handles_missing_json():
    """Parser should raise JSONExtractionError when no JSON is found."""

    ocr_text = "No JSON"
    llm_response = "This is not JSON output."
    parser = InvoiceParser(client=FakeLLMClient(llm_response))

    with pytest.raises(JSONExtractionError):
        parser.parse(ocr_text)


def test_invoice_parser_handles_invalid_json():
    """Parser should raise JSONExtractionError for malformed JSON."""

    ocr_text = "invalid JSON"
    llm_response = "Result: {invalid json}"
    parser = InvoiceParser(client=FakeLLMClient(llm_response))

    with pytest.raises(JSONExtractionError):
        parser.parse(ocr_text)


def test_invoice_parser_handles_validation_error():
    """Parser should raise JSONValidationError for schema issues."""

    ocr_text = "Missing vendor"
    llm_response = '{"invoice_number": "123", "items": []}'
    parser = InvoiceParser(client=FakeLLMClient(llm_response))

    with pytest.raises(JSONValidationError):
        parser.parse(ocr_text)
