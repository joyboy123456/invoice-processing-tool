"""Demonstration of edge case handling in the invoice parser."""

import sys
from decimal import Decimal

sys.path.insert(0, '/home/engine/project')

from invoice import InvoiceParser, JSONExtractionError, JSONValidationError
from llm.client import ChatCompletionClient


class MockLLMClient:
    """Mock LLM client for testing edge cases."""

    def __init__(self, response_text: str):
        self.response_text = response_text

    def create_completion(self, messages, *args, **kwargs):
        """Return predefined response."""
        return self.response_text

    def close(self):
        """No-op close."""
        pass


def test_json_wrapped_in_text():
    """Test extraction from JSON wrapped in markdown."""

    response = '''
    Here is the extracted invoice data:
    
    ```json
    {
      "vendor": {
        "name": "北京贸易公司",
        "address": "北京市朝阳区XX路123号",
        "tax_id": "91110000123456789X"
      },
      "invoice_number": "20240501001",
      "invoice_date": "2024-05-01",
      "currency": "CNY",
      "subtotal": "1000.00",
      "tax": "130.00",
      "total": "1130.00",
      "items": [
        {
          "description": "咨询服务费",
          "quantity": "1",
          "unit_price": "1000.00",
          "line_total": "1000.00"
        }
      ],
      "notes": "感谢您的惠顾"
    }
    ```
    
    Let me know if you need any adjustments.
    '''

    client = MockLLMClient(response)
    parser = InvoiceParser(client)

    try:
        result = parser.parse("Sample OCR text")
        print("✓ Successfully parsed JSON wrapped in markdown")
        print(f"  Vendor: {result.extraction.vendor.name}")
        print(f"  Total: {result.extraction.total}")
        print(f"  Items: {len(result.extraction.items)}")
        assert result.extraction.total == Decimal("1130.00")
        assert result.extraction.vendor.name == "北京贸易公司"
    except Exception as e:
        print(f"✗ Failed to parse wrapped JSON: {e}")


def test_no_json_in_response():
    """Test handling when there's no JSON in response."""

    response = "I'm sorry, I couldn't extract any invoice data from that text."

    client = MockLLMClient(response)
    parser = InvoiceParser(client)

    try:
        result = parser.parse("Invalid OCR text")
        print("✗ Should have raised JSONExtractionError")
    except JSONExtractionError as e:
        print(f"✓ Correctly caught JSONExtractionError: {e}")
    except Exception as e:
        print(f"✗ Unexpected error: {e}")


def test_invalid_json_syntax():
    """Test handling of invalid JSON syntax."""

    response = "{invalid json with missing quotes and commas}"

    client = MockLLMClient(response)
    parser = InvoiceParser(client)

    try:
        result = parser.parse("OCR text")
        print("✗ Should have raised JSONExtractionError")
    except JSONExtractionError as e:
        print(f"✓ Correctly caught JSONExtractionError for invalid syntax: {e}")
    except Exception as e:
        print(f"✗ Unexpected error: {e}")


def test_valid_json_invalid_schema():
    """Test handling when JSON is valid but doesn't match schema."""

    response = '{"wrong_field": "value", "missing_required": "fields"}'

    client = MockLLMClient(response)
    parser = InvoiceParser(client)

    try:
        result = parser.parse("OCR text")
        print("✗ Should have raised JSONValidationError")
    except JSONValidationError as e:
        print(f"✓ Correctly caught JSONValidationError: {e}")
    except Exception as e:
        print(f"✗ Unexpected error: {e}")


def test_numeric_string_coercion():
    """Test that numeric strings are coerced to Decimal."""

    response = '''
    {
      "vendor": {"name": "测试公司", "address": "", "tax_id": ""},
      "invoice_number": "TEST001",
      "invoice_date": "2024-06-01",
      "currency": "CNY",
      "subtotal": "500",
      "tax": "65.00",
      "total": "565.00",
      "items": [
        {
          "description": "测试商品",
          "quantity": "2",
          "unit_price": "250",
          "line_total": "500"
        }
      ],
      "notes": ""
    }
    '''

    client = MockLLMClient(response)
    parser = InvoiceParser(client)

    try:
        result = parser.parse("OCR text")
        print("✓ Successfully coerced numeric strings to Decimal")
        print(f"  Subtotal: {result.extraction.subtotal} (type: {type(result.extraction.subtotal).__name__})")
        print(f"  Quantity: {result.extraction.items[0].quantity} (rounded to 2 decimals)")
        assert result.extraction.subtotal == Decimal("500.00")
        assert result.extraction.items[0].quantity == Decimal("2.00")
        assert result.extraction.items[0].unit_price == Decimal("250.00")
    except Exception as e:
        print(f"✗ Failed numeric coercion test: {e}")


def test_json_with_extra_text():
    """Test extraction from response with explanatory text before and after."""

    response = '''
    Based on the OCR text provided, I've extracted the following invoice information.
    Please note that some fields were unclear and have been left empty.
    
    {"vendor": {"name": "上海测试有限公司", "address": "上海市浦东新区", "tax_id": "123456789"}, "invoice_number": "INV-2024-001", "invoice_date": "2024-03-15", "currency": "cny", "subtotal": "800.00", "tax": "104.00", "total": "904.00", "items": [{"description": "软件开发服务", "quantity": "8", "unit_price": "100.00", "line_total": "800.00"}], "notes": ""}
    
    I hope this helps! Let me know if you need any clarification.
    '''

    client = MockLLMClient(response)
    parser = InvoiceParser(client)

    try:
        result = parser.parse("OCR text")
        print("✓ Successfully extracted JSON with surrounding text")
        print(f"  Currency: {result.extraction.currency} (normalized to uppercase)")
        print(f"  Items quantity: {result.extraction.items[0].quantity}")
        assert result.extraction.currency == "CNY"
        assert result.extraction.total == Decimal("904.00")
    except Exception as e:
        print(f"✗ Failed to handle JSON with extra text: {e}")


if __name__ == "__main__":
    print("=" * 60)
    print("Invoice Parser Edge Case Testing")
    print("=" * 60)
    print()

    print("Test 1: JSON wrapped in markdown")
    print("-" * 60)
    test_json_wrapped_in_text()
    print()

    print("Test 2: No JSON in response")
    print("-" * 60)
    test_no_json_in_response()
    print()

    print("Test 3: Invalid JSON syntax")
    print("-" * 60)
    test_invalid_json_syntax()
    print()

    print("Test 4: Valid JSON but invalid schema")
    print("-" * 60)
    test_valid_json_invalid_schema()
    print()

    print("Test 5: Numeric string coercion")
    print("-" * 60)
    test_numeric_string_coercion()
    print()

    print("Test 6: JSON with extra explanatory text")
    print("-" * 60)
    test_json_with_extra_text()
    print()

    print("=" * 60)
    print("All tests completed!")
    print("=" * 60)
