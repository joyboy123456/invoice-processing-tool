from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(slots=True)
class DeepseekSettings:
    api_key: str | None
    base_url: str | None
    model: str | None


def get_deepseek_settings() -> DeepseekSettings:
    """Load Deepseek OCR configuration from environment variables."""
    return DeepseekSettings(
        api_key=os.environ.get("DEEPSEEK_API_KEY"),
        base_url=os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        model=os.environ.get("DEEPSEEK_OCR_MODEL", "invoice-ocr"),
    )


__all__ = ["DeepseekSettings", "get_deepseek_settings"]
