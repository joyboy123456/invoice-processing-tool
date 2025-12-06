from decimal import Decimal

import pytest

from pipeline.llm_parser import (
    extract_json_from_response,
    parse_llm_response,
)


class TestExtractJsonFromResponse:
    """Tests for extracting JSON from LLM responses with extra text."""

    def test_plain_json_array(self):
        response = '[{"description": "Item", "amount": "10.50"}]'
        result = extract_json_from_response(response)
        assert result == response

    def test_json_with_leading_text(self):
        response = 'Here is the data:\n[{"description": "Item", "amount": "10.50"}]'
        result = extract_json_from_response(response)
        assert "[" in result and "]" in result

    def test_json_with_trailing_text(self):
        response = '[{"description": "Item", "amount": "10.50"}]\n\nHope this helps!'
        result = extract_json_from_response(response)
        assert "[" in result and "]" in result

    def test_json_with_both_leading_and_trailing_text(self):
        response = """
        Some text before the JSON.
        [
          {"description": "Item A", "amount": "10.50"},
          {"description": "Item B", "amount": "20.75"}
        ]
        Some text after the JSON.
        """
        result = extract_json_from_response(response)
        assert "[" in result and "]" in result
        assert "Item A" in result

    def test_json_object_instead_of_array(self):
        response = 'Info: {"description": "Item", "amount": "10.50"}'
        result = extract_json_from_response(response)
        assert "{" in result and "}" in result

    def test_no_valid_json_raises_error(self):
        response = "This is just plain text with no JSON at all."
        with pytest.raises(ValueError, match="No valid JSON found"):
            extract_json_from_response(response)


class TestParseLlmResponse:
    """Tests for parsing LLM responses into structured records."""

    def test_parse_simple_response(self):
        response = '[{"description": "Item A", "amount": "10.50"}]'
        records = parse_llm_response(response)

        assert len(records) == 1
        assert records[0].description == "Item A"
        assert records[0].amount == Decimal("10.50")

    def test_parse_multiple_records(self):
        response = """
        [
          {"description": "Item A", "amount": "10.50"},
          {"description": "Item B", "amount": "20.75"},
          {"description": "Item C", "amount": "5.25"}
        ]
        """
        records = parse_llm_response(response)

        assert len(records) == 3
        assert records[0].description == "Item A"
        assert records[1].description == "Item B"
        assert records[2].description == "Item C"

    def test_parse_preserves_decimal_precision(self):
        response = '[{"description": "Item", "amount": "10.505"}]'
        records = parse_llm_response(response)

        assert records[0].amount == Decimal("10.505")
        # Verify it's actually a Decimal
        assert isinstance(records[0].amount, Decimal)

    def test_parse_with_integer_amount(self):
        response = '[{"description": "Item", "amount": 100}]'
        records = parse_llm_response(response)

        assert records[0].amount == Decimal("100")

    def test_parse_response_with_extra_text(self):
        response = 'Here are the items:\n[{"description": "Item A", "amount": "10.50"}]'
        records = parse_llm_response(response)

        assert len(records) == 1
        assert records[0].description == "Item A"

    def test_parse_empty_array(self):
        response = "[]"
        records = parse_llm_response(response)

        assert len(records) == 0

    def test_parse_missing_amount_raises_error(self):
        response = '[{"description": "Item A"}]'
        with pytest.raises(ValueError, match="Missing 'amount'"):
            parse_llm_response(response)

    def test_parse_non_list_raises_error(self):
        response = '{"description": "Item A", "amount": "10.50"}'
        with pytest.raises(ValueError, match="Expected a list"):
            parse_llm_response(response)
