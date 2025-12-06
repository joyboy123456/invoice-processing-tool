from decimal import Decimal

from openpyxl import load_workbook

from pipeline.excel_exporter import export_to_excel
from pipeline.llm_parser import ParsedRecord
from pipeline.summarizer import summarize_records


def test_summarize_records_total_precision(tmp_path):
    records = [
        ParsedRecord(description="Item A", amount=Decimal("0.10")),
        ParsedRecord(description="Item B", amount=Decimal("0.20")),
    ]

    summary = summarize_records(records)

    assert summary["total_amount"] == Decimal("0.30")


def test_export_to_excel_preserves_decimal_precision(tmp_path):
    records = [
        ParsedRecord(description="Item A", amount=Decimal("0.10")),
        ParsedRecord(description="Item B", amount=Decimal("0.20")),
    ]
    summary = summarize_records(records)
    output_path = tmp_path / "output.xlsx"

    export_to_excel(records, summary, output_path)

    assert output_path.exists()

    wb = load_workbook(output_path)
    ws_records = wb["Records"]
    ws_summary = wb["Summary"]

    # Check records - values should match exactly when read back
    assert ws_records.cell(row=2, column=2).value == 0.1
    assert ws_records.cell(row=3, column=2).value == 0.2

    # Check summary - total should equal 0.3 exactly
    assert ws_summary.cell(row=2, column=2).value == 0.3

    wb.close()
