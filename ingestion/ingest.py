from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Sequence

from models import InvoiceDocument
from ocr.base import OCRProvider, OCRProviderError, OCRResult
from ocr.processing import extract_with_fallback
from ocr.utils import ALLOWED_EXTENSIONS, get_file_extension, guess_mimetype

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class UploadedFile:
    """Represents an uploaded file to be ingested."""

    filename: str
    content: bytes
    content_type: str | None = None

    @property
    def size(self) -> int:
        return len(self.content)

    @classmethod
    def from_path(cls, path: Path, content_type: str | None = None) -> "UploadedFile":
        return cls(
            filename=path.name,
            content=path.read_bytes(),
            content_type=content_type,
        )


class DocumentIngestionHelper:
    """Handles multi-file ingestion and OCR extraction for invoices."""

    def __init__(self, provider: OCRProvider, *, use_fallback: bool = True) -> None:
        self.provider = provider
        self.use_fallback = use_fallback

    def ingest(self, files: Iterable[UploadedFile]) -> List[InvoiceDocument]:
        documents: List[InvoiceDocument] = []
        for uploaded in files:
            self._validate(uploaded)
            mimetype = uploaded.content_type or guess_mimetype(uploaded.filename)
            ocr_result = self._extract(uploaded)
            metadata = {
                "original_filename": uploaded.filename,
                "provider_used": ocr_result.provider,
            }
            documents.append(
                InvoiceDocument.from_ocr_result(
                    ocr_result,
                    mimetype=mimetype,
                    file_size=uploaded.size,
                    metadata=metadata,
                )
            )

        return documents

    def ingest_paths(self, paths: Sequence[str | Path]) -> List[InvoiceDocument]:
        uploads = [
            UploadedFile.from_path(Path(path))
            for path in paths
        ]
        return self.ingest(uploads)

    def _extract(self, uploaded: UploadedFile) -> OCRResult:
        if self.use_fallback:
            return extract_with_fallback(self.provider, uploaded.content, uploaded.filename)

        try:
            return self.provider.extract_text(uploaded.content, uploaded.filename)
        except OCRProviderError as exc:
            logger.error("OCR extraction failed for %s: %s", uploaded.filename, exc)
            raise

    def _validate(self, uploaded: UploadedFile) -> None:
        extension = get_file_extension(uploaded.filename)
        if extension not in ALLOWED_EXTENSIONS:
            allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
            raise ValueError(
                f"Unsupported file extension '{extension}' for {uploaded.filename}. "
                f"Allowed extensions: {allowed}."
            )

        if uploaded.size == 0:
            raise ValueError(f"Uploaded file {uploaded.filename} is empty.")


__all__ = ["DocumentIngestionHelper", "UploadedFile"]
