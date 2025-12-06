"""Structured invoice schemas and monetary helpers."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import List

from pydantic import BaseModel, Field, validator


def parse_decimal(value: str | Decimal | int | float) -> Decimal:
    """Parse a value to Decimal, handling various input types.

    Args:
        value: String, Decimal, int, or float value

    Returns:
        Decimal rounded to 2 decimal places

    Raises:
        ValueError: If the value cannot be parsed as a decimal
    """
    if isinstance(value, Decimal):
        return value.quantize(Decimal("0.01"))

    if isinstance(value, (int, float)):
        return Decimal(str(value)).quantize(Decimal("0.01"))

    if isinstance(value, str):
        value = value.strip()
        if not value:
            return Decimal("0.00")

        value = value.replace(",", "")

        try:
            return Decimal(value).quantize(Decimal("0.01"))
        except InvalidOperation as e:
            raise ValueError(f"Cannot parse '{value}' as decimal: {e}")

    raise ValueError(f"Cannot parse type {type(value)} as decimal")


class VendorInfo(BaseModel):
    """Vendor/seller information from invoice."""

    name: str = Field(default="", description="Vendor name or company name")
    address: str = Field(default="", description="Vendor address")
    tax_id: str = Field(default="", description="Tax ID or business registration number")


class LineItem(BaseModel):
    """A single line item from an invoice."""

    description: str = Field(description="Item or service description")
    quantity: Decimal = Field(default=Decimal("0.00"), description="Quantity")
    unit_price: Decimal = Field(default=Decimal("0.00"), description="Unit price")
    line_total: Decimal = Field(default=Decimal("0.00"), description="Line total amount")

    @validator("quantity", "unit_price", "line_total", pre=True)
    def coerce_to_decimal(cls, v):
        """Coerce numeric strings to Decimal with 2 decimal places."""
        if v is None:
            return Decimal("0.00")
        return parse_decimal(v)


class InvoiceExtraction(BaseModel):
    """Complete invoice extraction result."""

    vendor: VendorInfo = Field(default_factory=VendorInfo, description="Vendor information")
    invoice_number: str = Field(default="", description="Invoice number")
    invoice_date: str = Field(default="", description="Invoice date (YYYY-MM-DD)")
    currency: str = Field(default="CNY", description="Currency code")
    subtotal: Decimal = Field(default=Decimal("0.00"), description="Subtotal before tax")
    tax: Decimal = Field(default=Decimal("0.00"), description="Tax amount")
    total: Decimal = Field(default=Decimal("0.00"), description="Total amount including tax")
    items: List[LineItem] = Field(default_factory=list, description="List of line items")
    notes: str = Field(default="", description="Additional notes or remarks")

    @validator("subtotal", "tax", "total", pre=True)
    def coerce_to_decimal(cls, v):
        """Coerce numeric strings to Decimal with 2 decimal places."""
        if v is None:
            return Decimal("0.00")
        return parse_decimal(v)

    @validator("currency")
    def normalize_currency(cls, v):
        """Normalize currency code to uppercase."""
        return v.upper() if v else "CNY"

    def calculate_totals(self) -> Decimal:
        """Calculate total from line items.

        Returns:
            Sum of all line item totals
        """
        return sum((item.line_total for item in self.items), Decimal("0.00"))


def format_currency(amount: Decimal, currency: str = "CNY") -> str:
    """Format a decimal amount with currency symbol.

    Args:
        amount: Decimal amount
        currency: Currency code (e.g., 'CNY', 'USD')

    Returns:
        Formatted string with currency
    """
    symbols = {
        "CNY": "¥",
        "USD": "$",
        "EUR": "€",
        "GBP": "£",
    }
    symbol = symbols.get(currency.upper(), currency)
    return f"{symbol}{amount:,.2f}"
