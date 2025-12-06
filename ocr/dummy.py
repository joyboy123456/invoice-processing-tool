import hashlib

from ocr.base import OCRProvider, OCRResult, PageText


class DummyOCRProvider(OCRProvider):
    """A deterministic dummy OCR provider for testing and demonstration.
    
    Returns predictable stub content based on the filename.
    No external dependencies or credentials required.
    """

    def __init__(self) -> None:
        super().__init__(name="dummy")

    def extract_text(self, file_bytes: bytes, filename: str) -> OCRResult:
        """Generate deterministic stub OCR results for any file."""
        file_hash = hashlib.md5(file_bytes).hexdigest()[:8]
        
        num_pages = (len(file_bytes) % 5) + 1
        
        pages = []
        for page_num in range(1, num_pages + 1):
            text = self._generate_page_text(filename, file_hash, page_num)
            page_text = PageText(
                page_number=page_num,
                text=text,
                metadata={
                    "confidence": 0.99,
                    "language": "en",
                    "generated": True,
                }
            )
            pages.append(page_text)
        
        return OCRResult(
            filename=filename,
            pages=pages,
            provider=self.name,
            metadata={
                "file_hash": file_hash,
                "file_size": len(file_bytes),
                "stub": True,
            }
        )

    def _generate_page_text(self, filename: str, file_hash: str, page_num: int) -> str:
        """Generate deterministic stub text for a page."""
        return f"""DUMMY OCR OUTPUT - Page {page_num}
Document: {filename}
Hash: {file_hash}

Invoice #INV-{file_hash.upper()}-{page_num:03d}
Date: 2024-01-{page_num:02d}
Amount: ${(page_num * 100):.2f}

This is a deterministic stub for testing and demonstration.
The content is generated based on the filename and file hash.

Line items:
- Item {page_num}.1: Product A - $50.00
- Item {page_num}.2: Product B - $30.00
- Item {page_num}.3: Product C - $20.00

Total: ${(page_num * 100):.2f}
"""


__all__ = ["DummyOCRProvider"]
