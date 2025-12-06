"""OpenAI-compatible chat completions client using httpx."""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from typing import Any, Dict, Iterable, Optional

import httpx

logger = logging.getLogger(__name__)

RETRY_STATUS_CODES = {408, 409, 425, 429, 500, 502, 503, 504}


class LLMClientError(Exception):
    """Base exception for LLM client errors."""


class RetryableError(LLMClientError):
    """Transient error that can be retried."""


@dataclass(slots=True)
class ChatMessage:
    """A single chat message."""

    role: str
    content: str

    def to_dict(self) -> Dict[str, str]:
        """Serialize the message for the OpenAI API."""

        return {"role": self.role, "content": self.content}


class ChatCompletionClient:
    """OpenAI-compatible chat completions client using httpx.

    Supports configurable ``base_url``, ``model`` and ``api_key`` along with
    structured logging and simple retry behaviour for transient errors.
    """

    def __init__(
        self,
        base_url: str = "https://api.openai.com/v1",
        model: str = "gpt-4o-mini",
        api_key: Optional[str] = None,
        timeout: float = 60.0,
        max_retries: int = 3,
        retry_backoff: float = 1.5,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max(0, max_retries)
        self.retry_backoff = max(1.0, retry_backoff)
        self._client = httpx.Client(
            base_url=self.base_url,
            timeout=timeout,
            headers={"Content-Type": "application/json"},
            transport=transport,
        )

    def __enter__(self) -> "ChatCompletionClient":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def close(self) -> None:
        """Close the underlying HTTP client."""

        self._client.close()

    def create_completion(
        self,
        messages: Iterable[ChatMessage],
        temperature: float = 0.1,
        max_tokens: int = 1024,
        **kwargs: Any,
    ) -> str:
        """Create a chat completion and return the assistant content string."""

        payload = {
            "model": self.model,
            "messages": [msg.to_dict() for msg in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if kwargs:
            payload.update(kwargs)

        attempt = 0
        last_error: Optional[Exception] = None

        while attempt <= self.max_retries:
            if attempt:
                delay = self._compute_backoff(attempt)
                logger.info(
                    "Retrying LLM request (attempt %s/%s) after %.2fs", 
                    attempt + 1,
                    self.max_retries + 1,
                    delay,
                )
                time.sleep(delay)

            try:
                logger.info(
                    "Dispatching chat completion request to %s (attempt %s/%s)",
                    f"{self.base_url}/chat/completions",
                    attempt + 1,
                    self.max_retries + 1,
                )
                logger.debug("LLM request payload: %s", json.dumps(payload, ensure_ascii=False, indent=2))

                response = self._client.post(
                    "/chat/completions",
                    headers=self._build_headers(),
                    json=payload,
                )

                logger.info("LLM response status: %s", response.status_code)

                if response.status_code in RETRY_STATUS_CODES:
                    raise RetryableError(self._format_error(response))

                if response.status_code >= 400:
                    raise LLMClientError(self._format_error(response))

                response_data = response.json()
                logger.debug(
                    "LLM response JSON: %s", json.dumps(response_data, ensure_ascii=False, indent=2)
                )

                content = self._extract_content(response_data)
                logger.info("LLM completion received (%d characters)", len(content))
                return content

            except RetryableError as exc:
                last_error = exc
                attempt += 1
                continue
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                logger.warning("Network error when contacting LLM: %s", exc)
                last_error = exc
                attempt += 1
                continue
            except (httpx.HTTPError, json.JSONDecodeError) as exc:
                logger.error("HTTP/JSON error during LLM call: %s", exc)
                raise LLMClientError(f"Request failed: {exc}") from exc

        raise LLMClientError(f"Failed to obtain completion after retries: {last_error}")

    def _compute_backoff(self, attempt: int) -> float:
        """Compute backoff delay for a given attempt (>=1)."""

        if attempt <= 0:
            return 0.0
        return self.retry_backoff ** attempt

    def _build_headers(self) -> Dict[str, str]:
        headers: Dict[str, str] = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _extract_content(self, data: Dict[str, Any]) -> str:
        """Extract assistant message content from response payload."""

        choices = data.get("choices")
        if not choices:
            raise LLMClientError("No choices returned by LLM")

        message = choices[0].get("message")
        if not message or "content" not in message:
            raise LLMClientError("Malformed response payload: missing message content")

        return str(message["content"])

    def _format_error(self, response: httpx.Response) -> str:
        """Format API error responses for logging and exceptions."""

        try:
            data = response.json()
            return json.dumps(data, ensure_ascii=False)
        except json.JSONDecodeError:
            return response.text


def create_client_from_config(
    base_url: str,
    model: str,
    api_key: Optional[str] = None,
    timeout: float = 60.0,
    max_retries: int = 3,
    retry_backoff: float = 1.5,
) -> ChatCompletionClient:
    """Factory helper to instantiate a chat completion client from config."""

    return ChatCompletionClient(
        base_url=base_url,
        model=model,
        api_key=api_key,
        timeout=timeout,
        max_retries=max_retries,
        retry_backoff=retry_backoff,
    )
