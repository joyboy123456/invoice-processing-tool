"""Excel exporter for aggregated invoice data."""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from io import BytesIO
from typing import Iterable, Optional

import pandas as pd
from openpyxl.utils import get_column_letter

from invoice.aggregator import AggregationResult


_NUMBER_FORMAT = "#,##0.00"


def export_to_excel(
    aggregation: AggregationResult,
    *,
    generated_at: Optional[datetime] = None,
) -> tuple[str, BytesIO]:
    """Export aggregated invoice data to an Excel workbook.

    Returns a tuple with the generated filename and an in-memory buffer
    containing the Excel data.
    """
    timestamp = generated_at or datetime.now(timezone.utc)

    details_df = _build_details_dataframe(aggregation)
    summary_df = _build_summary_dataframe(aggregation, timestamp=timestamp)

    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        details_df.to_excel(writer, index=False, sheet_name="Details")
        summary_df.to_excel(writer, index=False, sheet_name="Summary")

        workbook = writer.book
        _autofit_columns(workbook["Details"], details_df)
        _autofit_columns(workbook["Summary"], summary_df)

        _apply_number_format(workbook["Details"], column_label="Amount")
        _apply_number_format(workbook["Summary"], column_label="Value")

    buffer.seek(0)
    filename = timestamp.strftime("invoices_%Y%m%d_%H%M.xlsx")
    return filename, buffer


def _build_details_dataframe(aggregation: AggregationResult) -> pd.DataFrame:
    rows = []
    for invoice in aggregation.invoices:
        rows.append(
            {
                "Document ID": invoice.document_id,
                "Vendor": invoice.vendor,
                "Category": invoice.category,
                "Start Date": invoice.start_date,
                "End Date": invoice.end_date,
                "Amount": float(invoice.amount_decimal),
                "Currency": invoice.currency,
                "Notes": invoice.notes or "",
            }
        )
    return pd.DataFrame(rows, columns=[
        "Document ID",
        "Vendor",
        "Category",
        "Start Date",
        "End Date",
        "Amount",
        "Currency",
        "Notes",
    ])


def _build_summary_dataframe(
    aggregation: AggregationResult,
    *,
    timestamp: datetime,
) -> pd.DataFrame:
    rows = []
    currency = aggregation.currency or ""

    for category, total in aggregation.category_totals.items():
        rows.append({"Metric": category, "Value": float(total), "Currency": currency})

    rows.extend(
        [
            {"Metric": "Usage Total", "Value": float(aggregation.usage_total), "Currency": currency},
            {"Metric": "Subsidy", "Value": float(aggregation.subsidy_amount), "Currency": currency},
            {"Metric": "Reimbursement Total", "Value": float(aggregation.reimbursement_total), "Currency": currency},
            {
                "Metric": "Generated At",
                "Value": timestamp.astimezone(timezone.utc).isoformat(timespec="seconds"),
                "Currency": "",
            },
            {"Metric": "Document Count", "Value": len(aggregation.invoices), "Currency": ""},
        ]
    )

    return pd.DataFrame(rows, columns=["Metric", "Value", "Currency"])


def _autofit_columns(sheet, dataframe: pd.DataFrame) -> None:
    for idx, column in enumerate(dataframe.columns, start=1):
        max_length = max(
            [len(str(column))]
            + [len(str(cell.value)) if cell.value is not None else 0 for cell in sheet[get_column_letter(idx)]]
        )
        sheet.column_dimensions[get_column_letter(idx)].width = min(max_length + 2, 60)


def _apply_number_format(sheet, *, column_label: str) -> None:
    header_map = {cell.value: cell.column for cell in next(sheet.iter_rows(min_row=1, max_row=1))}
    column_index = header_map.get(column_label)
    if column_index is None:
        return

    column_letter = get_column_letter(column_index)
    for cell in sheet[column_letter][1:]:  # skip header
        if isinstance(cell.value, (int, float, Decimal)):
            cell.number_format = _NUMBER_FORMAT


__all__ = ["export_to_excel"]
