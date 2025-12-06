"""Tests for invoice models and monetary helpers."""

from decimal import Decimal

import pytest

from invoice.models import (
    InvoiceExtraction,
    LineItem,
    VendorInfo,
    format_currency,
    parse_decimal,
)


def test_parse_decimal_from_string():
    """It should parse string values to Decimal with 2 decimal places."""

    assert parse_decimal("123.456") == Decimal("123.46")
    assert parse_decimal("100") == Decimal("100.00")
    assert parse_decimal("0.5") == Decimal("0.50")


def test_parse_decimal_handles_commas():
    """It should handle comma separators in strings."""

    assert parse_decimal("1,234.56") == Decimal("1234.56")
    assert parse_decimal("10,000") == Decimal("10000.00")


def test_parse_decimal_handles_empty_string():
    """It should return zero for empty strings."""

    assert parse_decimal("") == Decimal("0.00")
    assert parse_decimal("   ") == Decimal("0.00")


def test_parse_decimal_raises_on_invalid():
    """It should raise ValueError for invalid input."""

    with pytest.raises(ValueError):
        parse_decimal("not a number")


def test_line_item_coerces_numeric_strings():
    """LineItem should coerce string values to Decimal."""

    item = LineItem(
        description="Test Item",
        quantity="10",
        unit_price="99.99",
        line_total="999.90",
    )
    assert item.quantity == Decimal("10.00")
    assert item.unit_price == Decimal("99.99")
    assert item.line_total == Decimal("999.90")


def test_invoice_extraction_with_defaults():
    """InvoiceExtraction should work with default values."""

    invoice = InvoiceExtraction()
    assert invoice.vendor.name == ""
    assert invoice.currency == "CNY"
    assert invoice.total == Decimal("0.00")
    assert invoice.items == []


def test_invoice_extraction_normalizes_currency():
    """Currency should be normalized to uppercase."""

    invoice = InvoiceExtraction(currency="usd")
    assert invoice.currency == "USD"


def test_invoice_extraction_calculates_totals():
    """It should calculate total from line items."""

    items = [
        LineItem(description="Item 1", line_total="100.00"),
        LineItem(description="Item 2", line_total="50.50"),
    ]
    invoice = InvoiceExtraction(items=items)
    assert invoice.calculate_totals() == Decimal("150.50")


def test_format_currency_with_known_symbols():
    """It should format currency with known symbols."""

    assert format_currency(Decimal("100.50"), "CNY") == "¥100.50"
    assert format_currency(Decimal("1234.56"), "USD") == "$1,234.56"
    assert format_currency(Decimal("99.99"), "EUR") == "€99.99"


def test_format_currency_with_unknown_currency():
    """It should use currency code for unknown currencies."""

    assert format_currency(Decimal("100.00"), "XYZ") == "XYZ100.00"
