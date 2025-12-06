import io
import json
import threading
import time

import httpx
import pytest

from config import DeepSeekConfig
from ocr.deepseek import (
    DeepSeekConfigurationError,
    DeepSeekOCRClient,
    DeepSeekRequestError,
    DeepSeekResponseError,
    OCRResult,
)


@pytest.fixture
def valid_config():
    return DeepSeekConfig(
        api_key="test-api-key",
        endpoint="https://api.example.com/ocr",
        timeout=10,
        max_retries=3,
        rate_limit_per_second=2.0,
    )


@pytest.fixture
def mock_client(mocker):
    return mocker.Mock(spec=httpx.Client)


class TestDeepSeekConfig:
    def test_validate_missing_api_key(self):
        config = DeepSeekConfig(api_key=None, endpoint="https://example.com")
        ok, reason = config.validate()
        assert not ok
        assert "API key is missing" in reason

    def test_validate_missing_endpoint(self):
        config = DeepSeekConfig(api_key="key", endpoint=None)
        ok, reason = config.validate()
        assert not ok
        assert "endpoint is missing" in reason

    def test_validate_success(self):
        config = DeepSeekConfig(api_key="key", endpoint="https://example.com")
        ok, reason = config.validate()
        assert ok
        assert reason is None


class TestDeepSeekOCRClient:
    def test_init_with_client(self, valid_config, mock_client):
        ocr = DeepSeekOCRClient(valid_config, client=mock_client)
        assert ocr._client is mock_client
        assert not ocr._owns_client

    def test_init_without_client(self, valid_config):
        ocr = DeepSeekOCRClient(valid_config)
        assert ocr._owns_client
        assert isinstance(ocr._client, httpx.Client)

    def test_validate_config_missing_api_key(self, mock_client):
        config = DeepSeekConfig(api_key=None, endpoint="https://example.com")
        ocr = DeepSeekOCRClient(config, client=mock_client)
        with pytest.raises(DeepSeekConfigurationError, match="API key is missing"):
            ocr._validate_config()

    def test_rate_limit_enforcement(self, valid_config, mock_client):
        ocr = DeepSeekOCRClient(valid_config, client=mock_client)
        start = time.monotonic()
        ocr._wait_rate_limit_slot()
        ocr._wait_rate_limit_slot()
        elapsed = time.monotonic() - start
        min_interval = 1.0 / valid_config.rate_limit_per_second
        assert elapsed >= min_interval * 0.95

    def test_extract_text_success_single_page(self, valid_config, mock_client):
        mock_response = httpx.Response(
            status_code=200,
            json={"data": [{"page": 1, "text": "Page 1 content"}]},
        )
        mock_client.post.return_value = mock_response

        ocr = DeepSeekOCRClient(valid_config, client=mock_client)
        file_obj = io.BytesIO(b"fake-pdf-data")
        result = ocr.extract_text(file_obj, filename="test.pdf")

        assert isinstance(result, OCRResult)
        assert len(result.pages) == 1
        assert result.pages[0] == "Page 1 content"
        assert result.full_text == "Page 1 content"

    def test_extract_text_success_multi_page(self, valid_config, mock_client):
        mock_response = httpx.Response(
            status_code=200,
            json={
                "data": [
                    {"page": 1, "text": "First page"},
                    {"page": 2, "text": "Second page"},
                ]
            },
        )
        mock_client.post.return_value = mock_response

        ocr = DeepSeekOCRClient(valid_config, client=mock_client)
        file_obj = io.BytesIO(b"fake-multi-page-pdf")
        result = ocr.extract_text(file_obj, filename="multi.pdf")

        assert len(result.pages) == 2
        assert result.pages[0] == "First page"
        assert result.pages[1] == "Second page"
        assert "First page" in result.full_text
        assert "Second page" in result.full_text

    def test_extract_text_empty_file(self, valid_config, mock_client):
        ocr = DeepSeekOCRClient(valid_config, client=mock_client)
        file_obj = io.BytesIO(b"")
        with pytest.raises(DeepSeekRequestError, match="File is empty"):
            ocr.extract_text(file_obj)

    def test_extract_text_http_error_4xx(self, valid_config, mock_client):
        mock_response = httpx.Response(status_code=403, json={"error": "Forbidden"})
        mock_client.post.return_value = mock_response

        ocr = DeepSeekOCRClient(valid_config, client=mock_client)
        file_obj = io.BytesIO(b"data")

        with pytest.raises(DeepSeekRequestError, match="HTTP 403"):
            ocr.extract_text(file_obj)

    def test_extract_text_http_error_5xx_retry(self, valid_config, mock_client):
        mock_response = httpx.Response(status_code=503, json={"error": "Service Unavailable"})
        mock_client.post.return_value = mock_response

        ocr = DeepSeekOCRClient(valid_config, client=mock_client, backoff_factor=0.01, max_backoff=0.05)
        file_obj = io.BytesIO(b"data")

        with pytest.raises(DeepSeekRequestError, match="timed out after retries"):
            ocr.extract_text(file_obj)

        assert mock_client.post.call_count == valid_config.max_retries

    def test_extract_text_timeout_retry(self, valid_config, mock_client):
        mock_client.post.side_effect = httpx.TimeoutException("Request timed out")

        ocr = DeepSeekOCRClient(valid_config, client=mock_client, backoff_factor=0.01, max_backoff=0.05)
        file_obj = io.BytesIO(b"data")

        with pytest.raises(DeepSeekRequestError, match="timed out after retries"):
            ocr.extract_text(file_obj)

        assert mock_client.post.call_count == valid_config.max_retries

    def test_extract_text_invalid_json(self, valid_config, mock_client):
        mock_response = httpx.Response(status_code=200, content=b"not-json")
        mock_client.post.return_value = mock_response

        ocr = DeepSeekOCRClient(valid_config, client=mock_client)
        file_obj = io.BytesIO(b"data")

        with pytest.raises(DeepSeekResponseError, match="Failed to parse"):
            ocr.extract_text(file_obj)

    def test_extract_text_missing_data_structure(self, valid_config, mock_client):
        mock_response = httpx.Response(status_code=200, json={"unexpected": "structure"})
        mock_client.post.return_value = mock_response

        ocr = DeepSeekOCRClient(valid_config, client=mock_client)
        file_obj = io.BytesIO(b"data")

        with pytest.raises(DeepSeekResponseError, match="missing 'data'"):
            ocr.extract_text(file_obj)

    def test_normalize_pages_with_pages_key(self, valid_config, mock_client):
        payload = {"pages": [{"text": "Page A"}, {"text": "Page B"}]}
        ocr = DeepSeekOCRClient(valid_config, client=mock_client)
        result = ocr._normalize_pages(payload)
        assert len(result.pages) == 2
        assert result.pages[0] == "Page A"
        assert result.pages[1] == "Page B"

    def test_normalize_pages_single_text_object(self, valid_config, mock_client):
        payload = {"text": "Single page text"}
        ocr = DeepSeekOCRClient(valid_config, client=mock_client)
        result = ocr._normalize_pages(payload)
        assert len(result.pages) == 1
        assert result.pages[0] == "Single page text"

    def test_normalize_pages_list_format(self, valid_config, mock_client):
        payload = [{"text": "First"}, {"text": "Second"}]
        ocr = DeepSeekOCRClient(valid_config, client=mock_client)
        result = ocr._normalize_pages(payload)
        assert len(result.pages) == 2
        assert result.pages[0] == "First"
        assert result.pages[1] == "Second"

    def test_normalize_pages_empty_placeholder(self, valid_config, mock_client):
        payload = {"data": [{"page": 1}, {"page": 2, "text": "Content"}]}
        ocr = DeepSeekOCRClient(valid_config, client=mock_client)
        result = ocr._normalize_pages(payload)
        assert len(result.pages) == 2
        assert "[Page 1" in result.pages[0]
        assert result.pages[1] == "Content"

    def test_validate_connection_success(self, valid_config, mock_client):
        mock_response = httpx.Response(status_code=200)
        mock_client.head.return_value = mock_response

        ocr = DeepSeekOCRClient(valid_config, client=mock_client)
        ok, message = ocr.validate_connection()

        assert ok
        assert "reachable" in message

    def test_validate_connection_unauthorized(self, valid_config, mock_client):
        mock_response = httpx.Response(status_code=401)
        mock_client.head.return_value = mock_response

        ocr = DeepSeekOCRClient(valid_config, client=mock_client)
        ok, message = ocr.validate_connection()

        assert not ok
        assert "Unauthorized" in message

    def test_validate_connection_timeout(self, valid_config, mock_client):
        mock_client.head.side_effect = httpx.TimeoutException("Timed out")

        ocr = DeepSeekOCRClient(valid_config, client=mock_client)
        ok, message = ocr.validate_connection()

        assert not ok
        assert "Timed out" in message

    def test_rate_limit_thread_safety(self, valid_config, mock_client):
        ocr = DeepSeekOCRClient(valid_config, client=mock_client)
        results = []

        def worker():
            start = time.monotonic()
            ocr._wait_rate_limit_slot()
            elapsed = time.monotonic() - start
            results.append(elapsed)

        threads = [threading.Thread(target=worker) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        min_interval = 1.0 / valid_config.rate_limit_per_second
        total_elapsed = sum(results)
        assert total_elapsed >= min_interval * 4 * 0.95

    def test_extract_text_retry_success_after_failures(self, valid_config, mock_client):
        mock_client.post.side_effect = [
            httpx.TimeoutException("timeout"),
            httpx.Response(status_code=200, json={"data": [{"text": "Success"}]}),
        ]

        ocr = DeepSeekOCRClient(valid_config, client=mock_client, backoff_factor=0.01)
        file_obj = io.BytesIO(b"data")
        result = ocr.extract_text(file_obj)

        assert result.pages[0] == "Success"
        assert mock_client.post.call_count == 2

    def test_extract_text_nested_data_structure(self, valid_config, mock_client):
        mock_response = httpx.Response(
            status_code=200,
            json={"data": [{"data": {"text": "Nested content"}}]},
        )
        mock_client.post.return_value = mock_response

        ocr = DeepSeekOCRClient(valid_config, client=mock_client)
        file_obj = io.BytesIO(b"data")
        result = ocr.extract_text(file_obj)

        assert result.pages[0] == "Nested content"

    def test_extract_text_string_pages(self, valid_config, mock_client):
        mock_response = httpx.Response(status_code=200, json={"data": ["Page 1", "Page 2"]})
        mock_client.post.return_value = mock_response

        ocr = DeepSeekOCRClient(valid_config, client=mock_client)
        file_obj = io.BytesIO(b"data")
        result = ocr.extract_text(file_obj)

        assert len(result.pages) == 2
        assert result.pages[0] == "Page 1"
        assert result.pages[1] == "Page 2"
