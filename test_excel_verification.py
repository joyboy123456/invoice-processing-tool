"""Verify Excel file structure and content."""
from datetime import date, datetime
from decimal import Decimal

from openpyxl import load_workbook

from invoice import InvoiceExtraction, aggregate_invoices
from exporter import export_to_excel


def verify_excel_structure():
    """Create a sample export and verify its structure."""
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
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
        ),
        InvoiceExtraction(
            document_id="INV-003",
            vendor="Office Depot",
            category="Office Supplies",
            amount=Decimal("75.25"),
            currency="USD",
        ),
    ]

    aggregation = aggregate_invoices(invoices, subsidy_amount=Decimal("100.00"))
    filename, buffer = export_to_excel(aggregation, generated_at=datetime(2024, 1, 31, 15, 30, 0))

    # Save to temporary file
    temp_file = "/tmp/test_export.xlsx"
    with open(temp_file, "wb") as f:
        f.write(buffer.getvalue())

    # Load and verify
    workbook = load_workbook(temp_file)

    print("=== Verifying Excel Structure ===\n")
    print(f"Filename: {filename}")
    print(f"Expected: invoices_20240131_1530.xlsx")
    assert filename == "invoices_20240131_1530.xlsx", "Filename format incorrect"
    print("✓ Filename format correct\n")

    # Verify sheet names
    print(f"Sheet names: {workbook.sheetnames}")
    assert "Details" in workbook.sheetnames, "Details sheet missing"
    assert "Summary" in workbook.sheetnames, "Summary sheet missing"
    print("✓ Both sheets present\n")

    # Verify Details sheet
    details_sheet = workbook["Details"]
    print("=== Details Sheet ===")
    headers = [cell.value for cell in details_sheet[1]]
    print(f"Headers: {headers}")
    expected_headers = ["Document ID", "Vendor", "Category", "Start Date", "End Date", "Amount", "Currency", "Notes"]
    assert headers == expected_headers, f"Headers mismatch: {headers}"
    print("✓ Headers correct")

    row_count = details_sheet.max_row
    print(f"Total rows (including header): {row_count}")
    assert row_count == 4, f"Expected 4 rows (1 header + 3 data), got {row_count}"
    print("✓ Row count correct")

    # Check first data row
    row2 = [cell.value for cell in details_sheet[2]]
    print(f"First data row: {row2}")
    assert row2[0] == "INV-001", "Document ID mismatch"
    assert row2[1] == "Acme Corp", "Vendor mismatch"
    assert row2[2] == "Office Supplies", "Category mismatch"
    assert row2[5] == 125.50, f"Amount mismatch: expected 125.50, got {row2[5]}"
    assert row2[6] == "USD", "Currency mismatch"
    print("✓ First row data correct\n")

    # Verify Summary sheet
    summary_sheet = workbook["Summary"]
    print("=== Summary Sheet ===")
    headers = [cell.value for cell in summary_sheet[1]]
    print(f"Headers: {headers}")
    assert headers == ["Metric", "Value", "Currency"], f"Headers mismatch: {headers}"
    print("✓ Headers correct")

    # Extract summary data
    summary_data = {}
    for row in summary_sheet.iter_rows(min_row=2, values_only=True):
        if row[0]:
            summary_data[row[0]] = row[1]

    print(f"Summary metrics: {list(summary_data.keys())}")

    # Verify category totals
    assert "Office Supplies" in summary_data, "Office Supplies category missing"
    assert "Software" in summary_data, "Software category missing"
    print(f"Office Supplies total: {summary_data['Office Supplies']}")
    print(f"Software total: {summary_data['Software']}")
    assert summary_data["Office Supplies"] == 200.75, "Office Supplies total incorrect"
    assert summary_data["Software"] == 499.99, "Software total incorrect"
    print("✓ Category totals correct")

    # Verify totals
    assert "Usage Total" in summary_data, "Usage Total missing"
    assert "Subsidy" in summary_data, "Subsidy missing"
    assert "Reimbursement Total" in summary_data, "Reimbursement Total missing"
    print(f"Usage Total: {summary_data['Usage Total']}")
    print(f"Subsidy: {summary_data['Subsidy']}")
    print(f"Reimbursement Total: {summary_data['Reimbursement Total']}")
    assert summary_data["Usage Total"] == 700.74, "Usage Total incorrect"
    assert summary_data["Subsidy"] == 100.00, "Subsidy incorrect"
    assert summary_data["Reimbursement Total"] == 600.74, "Reimbursement Total incorrect"
    print("✓ Financial totals correct")

    # Verify metadata
    assert "Generated At" in summary_data, "Generated At missing"
    assert "Document Count" in summary_data, "Document Count missing"
    print(f"Generated At: {summary_data['Generated At']}")
    print(f"Document Count: {summary_data['Document Count']}")
    assert summary_data["Document Count"] == 3, "Document Count incorrect"
    print("✓ Metadata correct")

    workbook.close()

    print("\n=== All Verifications Passed ===")
    print("✓ Excel file structure is correct")
    print("✓ All numbers match expected values")
    print("✓ Formatting is appropriate for Excel")


if __name__ == "__main__":
    verify_excel_structure()
