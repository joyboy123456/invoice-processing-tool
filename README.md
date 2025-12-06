# Invoice Aggregator and Exporter

A Python library for aggregating invoice data and exporting it to Excel with proper decimal handling.

## Features

- **Decimal-safe aggregation**: Uses Python's `Decimal` type to avoid floating-point precision issues
- **Category-based totals**: Automatically groups and sums invoices by category
- **Subsidy support**: Calculates reimbursement total by subtracting subsidy from usage total
- **Excel export**: Generates formatted Excel files with two sheets:
  - **Details**: Lists all invoices with full information
  - **Summary**: Shows per-category totals plus overall metrics

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Basic Example

```python
from datetime import date
from decimal import Decimal

from invoice import InvoiceExtraction, aggregate_invoices
from exporter import export_to_excel

# Create invoice extractions
invoices = [
    InvoiceExtraction(
        document_id="INV-001",
        vendor="Acme Corp",
        category="Office Supplies",
        amount=Decimal("125.50"),
        currency="USD",
        start_date=date(2024, 1, 1),
        end_date=date(2024, 1, 31),
        notes="Paper and pens",
    ),
    InvoiceExtraction(
        document_id="INV-002",
        vendor="Tech Solutions",
        category="Software",
        amount=Decimal("499.99"),
        currency="USD",
    ),
]

# Aggregate with subsidy
aggregation = aggregate_invoices(invoices, subsidy_amount=Decimal("100.00"))

# Export to Excel
filename, buffer = export_to_excel(aggregation)

# Save to file
with open(filename, "wb") as f:
    f.write(buffer.getvalue())
```

### Aggregation Result

The `aggregate_invoices` function returns an `AggregationResult` object containing:

- `invoices`: List of processed invoice extractions
- `category_totals`: Dictionary mapping categories to their totals
- `usage_total`: Sum of all invoice amounts
- `subsidy_amount`: User-supplied subsidy amount
- `reimbursement_total`: Usage total minus subsidy
- `currency`: Detected currency (raises error if multiple currencies found)

### Excel Export

The `export_to_excel` function generates an Excel file with:

**Details Sheet:**
- Document ID
- Vendor
- Category
- Start Date
- End Date
- Amount (formatted as currency)
- Currency
- Notes

**Summary Sheet:**
- Per-category totals
- Usage Total
- Subsidy
- Reimbursement Total
- Generated At (ISO 8601 timestamp)
- Document Count

The filename follows the pattern: `invoices_YYYYMMDD_HHMM.xlsx`

## Running Tests

```bash
python test_export.py
```

## Module Structure

```
invoice/
├── __init__.py         # Package exports
├── models.py           # InvoiceExtraction model and utilities
└── aggregator.py       # Aggregation logic

exporter/
├── __init__.py         # Package exports
└── excel_exporter.py   # Excel generation logic
```

## Decimal Safety

All monetary calculations use Python's `Decimal` type with `ROUND_HALF_UP` rounding mode to ensure accurate financial calculations. All amounts are quantized to 2 decimal places for currency representation.
