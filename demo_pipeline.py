#!/usr/bin/env python3
"""Demo script to run the pipeline and generate a sample Excel file."""

import json
from pathlib import Path

from pipeline.workflow import run_pipeline


def mock_llm_call(text: str) -> str:
    """Mock LLM call that returns structured JSON data."""
    print(f"Mock LLM received {len(text)} characters")

    data = [
        {"description": "Office Supplies", "amount": "125.50"},
        {"description": "Software License", "amount": "499.99"},
        {"description": "Travel Expense", "amount": "1250.00"},
        {"description": "Consulting Fee", "amount": "2500.00"},
    ]

    return f"Here is the parsed data:\n{json.dumps(data, indent=2)}\n\nHope this helps!"


def main():
    print("🚀 Running OCR → LLM → Excel Pipeline Demo")
    print("=" * 60)

    files = {
        "invoice_001.pdf": [
            "Invoice #001\nOffice Supplies: $125.50",
            "Software License: $499.99",
        ],
        "invoice_002.pdf": [
            "Invoice #002\nTravel Expense: $1,250.00\nConsulting Fee: $2,500.00",
        ],
    }

    output_path = Path("demo_output.xlsx")

    print(f"\n📄 Processing {len(files)} files...")
    result_path = run_pipeline(files, mock_llm_call, output_path)

    print(f"\n✅ Success! Excel file generated at: {result_path}")
    print(f"📊 Open '{result_path}' to view the results.\n")


if __name__ == "__main__":
    main()
