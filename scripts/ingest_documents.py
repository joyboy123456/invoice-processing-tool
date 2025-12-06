#!/usr/bin/env python3
from __future__ import annotations

import argparse
import logging
import mimetypes
import sys
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ingestion import DocumentIngestionHelper, UploadedFile

logger = logging.getLogger("ingestion-script")


def build_provider(name: str):
    name = name.lower()
    if name == "dummy":
        from ocr.dummy import DummyOCRProvider
        return DummyOCRProvider()
    if name == "deepseek":
        from ocr.deepseek import DeepseekOCRProvider
        return DeepseekOCRProvider()
    raise ValueError(f"Unknown OCR provider '{name}'")


def load_files(paths: List[str]) -> List[UploadedFile]:
    uploads: List[UploadedFile] = []
    for path_str in paths:
        path = Path(path_str)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path_str}")
        content_type, _ = mimetypes.guess_type(path.name)
        uploads.append(
            UploadedFile(
                filename=path.name,
                content=path.read_bytes(),
                content_type=content_type,
            )
        )
    return uploads


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ingest documents using the OCR pipeline.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("files", nargs="+", help="Paths to files to ingest")
    parser.add_argument(
        "--provider",
        choices=["dummy", "deepseek"],
        default="dummy",
        help="OCR provider to use",
    )
    parser.add_argument(
        "--no-fallback",
        action="store_true",
        help="Disable simple text extraction fallback",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Logging level",
    )

    args = parser.parse_args()

    logging.basicConfig(level=getattr(logging, args.log_level))

    provider = build_provider(args.provider)
    uploads = load_files(args.files)

    helper = DocumentIngestionHelper(provider, use_fallback=not args.no_fallback)

    documents = helper.ingest(uploads)

    for doc in documents:
        logger.info(
            "Ingested %s (provider=%s, pages=%s)",
            doc.filename,
            doc.provider,
            len(doc.pages),
        )

        for page in doc.pages:
            logger.info(
                "Page %s text preview: %s",
                page.page_number,
                page.text[:120].replace("\n", " ") + ("..." if len(page.text) > 120 else ""),
            )


if __name__ == "__main__":
    main()
