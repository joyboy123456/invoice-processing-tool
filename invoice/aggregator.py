"""Helpers for aggregating invoice extraction results."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, Iterable, List, Optional

from invoice.models import DecimalLike, InvoiceExtraction, to_decimal

_DECIMAL_ZERO = Decimal("0")
_CURRENCY_QUANTIZER = Decimal("0.01")


def _quantize_currency(value: Decimal) -> Decimal:
    """Round a decimal value to two fractional digits using ``ROUND_HALF_UP`` rounding."""
    return value.quantize(_CURRENCY_QUANTIZER, rounding=ROUND_HALF_UP)


def _resolve_currency(invoices: Iterable[InvoiceExtraction]) -> Optional[str]:
    currencies = {invoice.currency for invoice in invoices if invoice.currency}
    if len(currencies) > 1:
        raise ValueError("Invoices contain multiple currencies; aggregation requires a single currency")
    return currencies.pop() if currencies else None


@dataclass(slots=True)
class AggregationResult:
    invoices: List[InvoiceExtraction]
    category_totals: Dict[str, Decimal]
    usage_total: Decimal
    subsidy_amount: Decimal
    reimbursement_total: Decimal
    currency: Optional[str]


def aggregate_invoices(
    extractions: Iterable[InvoiceExtraction],
    subsidy_amount: DecimalLike = Decimal("0"),
) -> AggregationResult:
    invoices: List[InvoiceExtraction] = []
    category_totals_accumulator: Dict[str, Decimal] = defaultdict(lambda: _DECIMAL_ZERO)
    usage_total = _DECIMAL_ZERO

    for extraction in extractions:
        amount = _quantize_currency(extraction.amount_decimal)
        sanitized_extraction = extraction.with_amount(amount)
        invoices.append(sanitized_extraction)
        category_totals_accumulator[sanitized_extraction.category] = (
            category_totals_accumulator[sanitized_extraction.category] + amount
        )
        usage_total += amount

    category_totals = {
        category: _quantize_currency(total) for category, total in category_totals_accumulator.items()
    }
    usage_total = _quantize_currency(usage_total)

    subsidy = _quantize_currency(to_decimal(subsidy_amount))
    reimbursement_total = _quantize_currency(usage_total - subsidy)

    currency = _resolve_currency(invoices)

    return AggregationResult(
        invoices=invoices,
        category_totals=dict(sorted(category_totals.items())),
        usage_total=usage_total,
        subsidy_amount=subsidy,
        reimbursement_total=reimbursement_total,
        currency=currency,
    )


__all__ = ["aggregate_invoices", "AggregationResult"]
