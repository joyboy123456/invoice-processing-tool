from decimal import Decimal
from typing import Dict, Iterable

from .llm_parser import ParsedRecord


def summarize_records(records: Iterable[ParsedRecord]) -> Dict[str, Decimal]:
    """Summarize records by computing the total amount."""
    totals = Decimal("0")
    for record in records:
        totals += record.amount
    return {"total_amount": totals}
