from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List
from uuid import UUID, uuid4

from ocr.base import OCRResult, PageText


@dataclass(slots=True)
class InvoiceDocument:
    """Normalized model for ingested invoice documents."""

    id: UUID = field(default_factory=uuid4)
    filename: str = ""
    mimetype: str = "application/octet-stream"
    file_size: int = 0
    provider: str = ""
    pages: List[PageText] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_ocr_result(
        cls,
        ocr_result: OCRResult,
        *,
        mimetype: str,
        file_size: int,
        metadata: Dict[str, Any] | None = None,
    ) -> "InvoiceDocument":
        doc_metadata = {**(metadata or {}), **ocr_result.metadata}
        return cls(
            filename=ocr_result.filename,
            mimetype=mimetype,
            file_size=file_size,
            provider=ocr_result.provider,
            pages=list(ocr_result.pages),
            metadata=doc_metadata,
        )

    @property
    def text(self) -> str:
        """Return the concatenated text for all pages."""
        return "\n\n".join(page.text for page in self.pages if page.text)


__all__ = ["InvoiceDocument"]
