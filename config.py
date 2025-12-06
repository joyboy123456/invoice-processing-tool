import os
from typing import Optional
from dotenv import load_dotenv

load_dotenv()


class DeepSeekConfig:
    def __init__(
        self,
        api_key: Optional[str] = None,
        endpoint: Optional[str] = None,
        timeout: int = 30,
        max_retries: int = 3,
        rate_limit_per_second: float = 2.0,
    ):
        self.api_key = api_key or os.getenv("DEEPSEEK_API_KEY")
        self.endpoint = endpoint or os.getenv(
            "DEEPSEEK_OCR_ENDPOINT",
            "https://api.deepseek.com/v1/ocr"
        )
        self.timeout = timeout
        self.max_retries = max_retries
        self.rate_limit_per_second = rate_limit_per_second

    def validate(self) -> tuple[bool, Optional[str]]:
        if not self.api_key:
            return False, "API key is missing. Set DEEPSEEK_API_KEY environment variable."
        if not self.endpoint:
            return False, "API endpoint is missing."
        return True, None
