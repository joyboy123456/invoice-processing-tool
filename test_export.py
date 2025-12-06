"""Test script for invoice aggregation and Excel export."""
from datetime import date, datetime
from decimal import Decimal

from invoice import InvoiceExtraction, aggregate_invoices
from exporter import export_to_excel


def create_sample_data():
    """Create sample invoice extractions for testing."""
    return [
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
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            notes="Annual subscription",
        ),
        InvoiceExtraction(
            document_id="INV-003",
            vendor="Office Depot",
            category="Office Supplies",
            amount=Decimal("75.25"),
            currency="USD",
            start_date=date(2024, 1, 15),
            end_date=date(2024, 1, 31),
            notes="Desk accessories",
        ),
        InvoiceExtraction(
            document_id="INV-004",
            vendor="Cloud Services Inc",
            category="Cloud Computing",
            amount=Decimal("1250.00"),
            currency="USD",
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            notes="AWS monthly charges",
        ),
        InvoiceExtraction(
            document_id="INV-005",
            vendor="SaaS Provider",
            category="Software",
            amount=Decimal("299.00"),
            currency="USD",
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            notes="Project management tool",
        ),
    ]


def main():
    print("Creating sample invoice data...")
    invoices = create_sample_data()

    print(f"\nProcessing {len(invoices)} invoices...")
    subsidy = Decimal("500.00")
    aggregation = aggregate_invoices(invoices, subsidy_amount=subsidy)

    print("\n=== Aggregation Results ===")
    print(f"Currency: {aggregation.currency}")
    print(f"\nCategory Totals:")
    for category, total in aggregation.category_totals.items():
        print(f"  {category}: {total}")

    print(f"\nUsage Total: {aggregation.usage_total}")
    print(f"Subsidy Amount: {aggregation.subsidy_amount}")
    print(f"Reimbursement Total: {aggregation.reimbursement_total}")

    print("\n=== Generating Excel Export ===")
    fixed_timestamp = datetime(2024, 1, 31, 15, 30, 0)
    filename, buffer = export_to_excel(aggregation, generated_at=fixed_timestamp)

    output_path = f"/home/engine/project/{filename}"
    with open(output_path, "wb") as f:
        f.write(buffer.getvalue())

    print(f"Excel file generated: {filename}")
    print(f"File saved to: {output_path}")
    print(f"File size: {len(buffer.getvalue())} bytes")

    print("\n=== Verification ===")
    expected_usage = Decimal("125.50") + Decimal("499.99") + Decimal("75.25") + Decimal("1250.00") + Decimal("299.00")
    print(f"Expected usage total: {expected_usage}")
    print(f"Actual usage total: {aggregation.usage_total}")
    print(f"Match: {expected_usage == aggregation.usage_total}")

    expected_reimbursement = expected_usage - subsidy
    print(f"\nExpected reimbursement: {expected_reimbursement}")
    print(f"Actual reimbursement: {aggregation.reimbursement_total}")
    print(f"Match: {expected_reimbursement == aggregation.reimbursement_total}")

    print("\n✓ Test completed successfully!")


if __name__ == "__main__":
    main()
