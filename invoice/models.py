"""Invoice domain models and helper utilities."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Optional, Union

DecimalLike = Union[Decimal, str, int, float]
DateLike = Union[date, datetime]


def to_decimal(value: DecimalLike) -> Decimal:
    """Convert supported numeric-ish values into a :class:`~decimal.Decimal`.

    This helper always creates the Decimal from a string representation to
    avoid floating point surprises when floats are provided.
    """
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int, float)):
        return Decimal(str(value))
    if isinstance(value, str):
        return Decimal(value)
    raise TypeError(f"Unsupported type for decimal conversion: {type(value)!r}")


@dataclass(slots=True)
class InvoiceExtraction:
    """Represents the relevant information extracted from an invoice document."""

    document_id: str
    vendor: str
    category: str
    amount: DecimalLike
    currency: str
    start_date: Optional[DateLike] = None
    end_date: Optional[DateLike] = None
    notes: Optional[str] = None
    # Store the Decimal coerced amount separately to avoid repeated conversions.
    _amount_decimal: Decimal = field(init=False, repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "_amount_decimal", to_decimal(self.amount))

    @property
    def amount_decimal(self) -> Decimal:
        """Decimal representation of the invoice amount."""
        return self._amount_decimal

    def with_amount(self, amount: Decimal) -> "InvoiceExtraction":
        """Return a new instance replacing the stored decimal amount."""
        return InvoiceExtraction(
            document_id=self.document_id,
            vendor=self.vendor,
            category=self.category,
            amount=amount,
            currency=self.currency,
            start_date=self.start_date,
            end_date=self.end_date,
            notes=self.notes,
        )


__all__ = ["DecimalLike", "DateLike", "InvoiceExtraction", "to_decimal"]
