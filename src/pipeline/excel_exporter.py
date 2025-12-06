from decimal import Decimal
from pathlib import Path
from typing import Dict, List

from openpyxl import Workbook

from .llm_parser import ParsedRecord


def export_to_excel(
    records: List[ParsedRecord], summary: Dict[str, Decimal], output_path: Path
) -> None:
    """Export parsed records and summary to an Excel file.

    Creates a workbook with:
    - Records sheet: description and amount for each record
    - Summary sheet: aggregated totals
    """
    wb = Workbook()

    # Records sheet
    ws_records = wb.active
    ws_records.title = "Records"
    ws_records.append(["Description", "Amount"])
    for record in records:
        # Keep Decimal as-is to preserve precision
        ws_records.append([record.description, float(record.amount)])

    # Summary sheet
    ws_summary = wb.create_sheet(title="Summary")
    ws_summary.append(["Metric", "Value"])
    for key, value in summary.items():
        ws_summary.append([key, float(value)])

    wb.save(output_path)
