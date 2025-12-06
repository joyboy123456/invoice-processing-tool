from pathlib import Path
from typing import Callable, Dict, Iterable

from .excel_exporter import export_to_excel
from .llm_parser import parse_llm_response
from .ocr import DummyOCR
from .summarizer import summarize_records


def run_pipeline(
    files: Dict[str, Iterable[str]],
    llm_call: Callable[[str], str],
    output_path: Path,
) -> Path:
    """Run the full pipeline: OCR -> LLM parse -> summary -> Excel export."""
    ocr = DummyOCR()
    pages = ocr.run(files)
    combined_text = "\n\n".join(page.text for page in pages)

    llm_response = llm_call(combined_text)
    records = parse_llm_response(llm_response)
    summary = summarize_records(records)

    export_to_excel(records, summary, output_path)
    return output_path
