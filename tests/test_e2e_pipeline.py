import json

from openpyxl import load_workbook

from pipeline.workflow import run_pipeline


def test_end_to_end_pipeline(tmp_path):
    files = {
        "doc1.txt": [
            "Item A: 12.34",
            "Item B: 56.78",
        ],
        "doc2.txt": [
            "Item C: 90.12",
        ],
    }

    def mock_llm(text: str) -> str:
        data = [
            {"description": "Item A", "amount": "12.34"},
            {"description": "Item B", "amount": "56.78"},
            {"description": "Item C", "amount": "90.12"},
        ]
        return json.dumps(data)

    output_path = tmp_path / "report.xlsx"
    run_pipeline(files, mock_llm, output_path)

    assert output_path.exists()

    wb = load_workbook(output_path)
    ws_records = wb["Records"]
    ws_summary = wb["Summary"]

    # Verify records sheet contents
    records = [
        (ws_records.cell(row=i, column=1).value, ws_records.cell(row=i, column=2).value)
        for i in range(2, 5)
    ]

    assert records == [
        ("Item A", 12.34),
        ("Item B", 56.78),
        ("Item C", 90.12),
    ]

    # Verify summary totals
    total = ws_summary.cell(row=2, column=2).value
    assert total == 12.34 + 56.78 + 90.12

    wb.close()
