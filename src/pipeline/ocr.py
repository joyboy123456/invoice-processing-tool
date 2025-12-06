from dataclasses import dataclass
from typing import Dict, Iterable, List


@dataclass(frozen=True)
class OCRPage:
    """Represents a single OCR page extracted from an input document."""

    file_name: str
    page_number: int
    text: str


class DummyOCR:
    """A deterministic OCR implementation for tests.

    The input should be a mapping where keys are file names and values are
    iterables of page-level text. The OCR runner will trim surrounding whitespace
    and emit a structured :class:`OCRPage` for every page.
    """

    def run(self, files: Dict[str, Iterable[str]]) -> List[OCRPage]:
        pages: List[OCRPage] = []
        for file_name, page_texts in files.items():
            for number, raw_text in enumerate(page_texts, start=1):
                text = raw_text.strip()
                pages.append(
                    OCRPage(
                        file_name=file_name,
                        page_number=number,
                        text=text,
                    )
                )
        return pages
