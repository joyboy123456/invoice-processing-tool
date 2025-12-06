from __future__ import annotations

import json
import logging
import mimetypes
import threading
import time
from dataclasses import dataclass
from typing import Any, BinaryIO, Dict, Iterable, List, Optional

import httpx

from config import DeepSeekConfig

logger = logging.getLogger(__name__)


class DeepSeekError(Exception):
    """Base exception for DeepSeek OCR errors."""


class DeepSeekConfigurationError(DeepSeekError):
    """Raised when configuration is invalid."""


class DeepSeekRequestError(DeepSeekError):
    """Raised when an HTTP request cannot be completed."""

    def __init__(self, message: str, *, status_code: Optional[int] = None):
        super().__init__(message)
        self.status_code = status_code


class DeepSeekResponseError(DeepSeekError):
    """Raised when the response JSON structure is unexpected."""


@dataclass
class OCRResult:
    pages: List[str]
    full_text: str
    raw_response: Any


class DeepSeekOCRClient:
    def __init__(
        self,
        config: DeepSeekConfig,
        *,
        client: Optional[httpx.Client] = None,
        logger_: Optional[logging.Logger] = None,
        backoff_factor: float = 0.6,
        max_backoff: float = 8.0,
        jitter: float = 0.1,
    ) -> None:
        self.config = config
        self.logger = logger_ or logger
        self.backoff_factor = backoff_factor
        self.max_backoff = max_backoff
        self.jitter = jitter

        self._min_interval = 0.0
        if self.config.rate_limit_per_second and self.config.rate_limit_per_second > 0:
            self._min_interval = 1.0 / self.config.rate_limit_per_second
        self._last_request_at = 0.0
        self._rate_lock = threading.Lock()

        if client is not None:
            self._client = client
            self._owns_client = False
        else:
            timeout = httpx.Timeout(self.config.timeout)
            headers = {"Authorization": f"Bearer {self.config.api_key}"}
            self._client = httpx.Client(timeout=timeout, headers=headers)
            self._owns_client = True

    def __del__(self) -> None:  # pragma: no cover - defensive cleanup
        if getattr(self, "_owns_client", False):
            try:
                self._client.close()
            except Exception:  # pragma: no cover - best effort cleanup
                pass

    def _validate_config(self) -> None:
        ok, reason = self.config.validate()
        if not ok:
            raise DeepSeekConfigurationError(reason or "Invalid DeepSeek configuration")

    def _wait_rate_limit_slot(self) -> None:
        if self._min_interval <= 0:
            return
        with self._rate_lock:
            now = time.monotonic()
            elapsed = now - self._last_request_at
            if elapsed < self._min_interval:
                time.sleep(self._min_interval - elapsed)
            self._last_request_at = time.monotonic()

    def _build_request_payload(
        self,
        content: bytes,
        filename: str,
        mime_type: Optional[str],
    ) -> Dict[str, Any]:
        guessed = mime_type or mimetypes.guess_type(filename)[0] or "application/octet-stream"
        return {"file": (filename, content, guessed)}

    def extract_text(
        self,
        file_obj: BinaryIO,
        *,
        filename: Optional[str] = None,
        mime_type: Optional[str] = None,
    ) -> OCRResult:
        self._validate_config()
        if filename is None:
            filename = getattr(file_obj, "name", "document")

        # Read bytes once so we can retry safely.
        file_bytes = file_obj.read()
        if not isinstance(file_bytes, (bytes, bytearray)):
            raise DeepSeekRequestError("Could not read file bytes for upload")
        if len(file_bytes) == 0:
            raise DeepSeekRequestError("File is empty; nothing to OCR")

        attempt = 0
        last_error: Optional[Exception] = None
        while attempt < self.config.max_retries:
            attempt += 1
            try:
                self._wait_rate_limit_slot()
                payload = self._build_request_payload(file_bytes, filename, mime_type)
                response = self._client.post(
                    self.config.endpoint,
                    files=payload,
                    headers={"Authorization": f"Bearer {self.config.api_key}"},
                )
                if response.status_code >= 400:
                    raise DeepSeekRequestError(
                        f"DeepSeek OCR responded with HTTP {response.status_code}",
                        status_code=response.status_code,
                    )
                try:
                    data = response.json()
                except (ValueError, json.JSONDecodeError) as exc:
                    raise DeepSeekResponseError("Failed to parse DeepSeek OCR response JSON") from exc

                result = self._normalize_pages(data)
                self.logger.info("DeepSeek OCR succeeded for %s (pages=%s)", filename, len(result.pages))
                return result
            except DeepSeekResponseError:
                # No retry for JSON parsing issues.
                self.logger.exception("DeepSeek OCR returned malformed response on attempt %s", attempt)
                raise
            except (httpx.TimeoutException, httpx.ConnectError, httpx.ReadTimeout, httpx.RequestError) as exc:
                last_error = exc
                self.logger.warning(
                    "DeepSeek OCR request failure attempt %s/%s: %s",
                    attempt,
                    self.config.max_retries,
                    exc,
                )
                self._apply_backoff(attempt)
            except DeepSeekRequestError as exc:
                last_error = exc
                should_retry = exc.status_code is not None and 500 <= exc.status_code < 600
                if should_retry and attempt < self.config.max_retries:
                    self.logger.warning(
                        "DeepSeek OCR server error attempt %s/%s: %s",
                        attempt,
                        self.config.max_retries,
                        exc,
                    )
                    self._apply_backoff(attempt)
                    continue
                self.logger.error("DeepSeek OCR request failed: %s", exc)
                raise

        message = "DeepSeek OCR request timed out after retries"
        if last_error:
            message = f"{message}: {last_error}"
        raise DeepSeekRequestError(message)

    def _apply_backoff(self, attempt: int) -> None:
        if attempt >= self.config.max_retries:
            return
        if self.backoff_factor <= 0:
            return
        sleep_for = min(self.max_backoff, self.backoff_factor * (2 ** (attempt - 1)))
        if self.jitter:
            sleep_for += self.jitter * (0.5 - time.monotonic() % 1)
        if sleep_for > 0:
            time.sleep(max(0.0, sleep_for))

    def _normalize_pages(self, payload: Any) -> OCRResult:
        pages = []
        raw_pages: Iterable[Any]

        if isinstance(payload, dict):
            if isinstance(payload.get("data"), list):
                raw_pages = payload["data"]
            elif isinstance(payload.get("pages"), list):
                raw_pages = payload["pages"]
            elif "text" in payload and isinstance(payload["text"], str):
                raw_pages = [payload]
            else:
                raise DeepSeekResponseError("DeepSeek OCR response missing 'data'/'pages'/'text'")
        elif isinstance(payload, list):
            raw_pages = payload
        else:
            raise DeepSeekResponseError("DeepSeek OCR response has unsupported format")

        for idx, item in enumerate(raw_pages, start=1):
            text = self._extract_text_from_page(item, idx)
            pages.append(text)

        if not pages:
            raise DeepSeekResponseError("DeepSeek OCR response contains no text")

        normalized = [page if page else f"[Page {i} empty]" for i, page in enumerate(pages, start=1)]
        full_text = "\n\n".join(normalized)
        return OCRResult(pages=normalized, full_text=full_text, raw_response=payload)

    def _extract_text_from_page(self, item: Any, index: int) -> str:
        if isinstance(item, dict):
            # Common response formats: {"page": 1, "text": "..."}
            text = item.get("text") or item.get("content")
            if isinstance(text, str):
                return text.strip()
            # Some APIs return nested structure
            if "data" in item and isinstance(item["data"], dict):
                nested_text = item["data"].get("text")
                if isinstance(nested_text, str):
                    return nested_text.strip()
        elif isinstance(item, str):
            return item.strip()
        elif isinstance(item, list):
            collected = [str(part).strip() for part in item if str(part).strip()]
            if collected:
                return " ".join(collected)

        placeholder = f"[Page {index}: OCR data unavailable]"
        self.logger.warning("DeepSeek OCR missing text for page %s", index)
        return placeholder

    def validate_connection(self) -> tuple[bool, str]:
        """Validate DeepSeek configuration by issuing a lightweight request."""
        self._validate_config()
        try:
            self._wait_rate_limit_slot()
            response = self._client.head(
                self.config.endpoint,
                headers={"Authorization": f"Bearer {self.config.api_key}"},
            )
        except httpx.TimeoutException:
            return False, "Timed out while contacting DeepSeek OCR endpoint"
        except httpx.RequestError as exc:
            return False, f"Failed to reach DeepSeek OCR endpoint: {exc}"

        if response.status_code in {200, 204, 405, 415}:
            return True, "DeepSeek OCR endpoint reachable"
        if response.status_code == 401:
            return False, "Unauthorized: check your API key"
        if response.status_code == 403:
            return False, "Forbidden: the API key lacks permission"
        return False, f"Unexpected status code {response.status_code} during validation"


__all__ = [
    "DeepSeekOCRClient",
    "DeepSeekConfig",
    "DeepSeekError",
    "DeepSeekConfigurationError",
    "DeepSeekRequestError",
    "DeepSeekResponseError",
    "OCRResult",
]
