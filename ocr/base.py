from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass(slots=True)
class PageText:
    """Represents a text block extracted from a single page."""

    page_number: int
    text: str
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class OCRResult:
    """Holds the aggregated OCR output for a document."""

    filename: str
    pages: List[PageText]
    provider: str
    metadata: Dict[str, Any] = field(default_factory=dict)


class OCRProviderError(Exception):
    """Base exception for OCR provider failures."""


class MissingCredentialsError(OCRProviderError):
    """Raised when a provider requires credentials that are not configured."""


class MalformedResponseError(OCRProviderError):
    """Raised when a provider returns an unexpected or unusable response."""


class OCRProvider(ABC):
    """Abstract base class for OCR providers."""

    def __init__(self, name: str | None = None) -> None:
        self.name = name or self.__class__.__name__.replace("Provider", "").lower()

    @abstractmethod
    def extract_text(self, file_bytes: bytes, filename: str) -> OCRResult:
        """Extract OCR text per page for the supplied document."""
        raise NotImplementedError


__all__ = [
    "PageText",
    "OCRResult",
    "OCRProvider",
    "OCRProviderError",
    "MissingCredentialsError",
    "MalformedResponseError",
]
