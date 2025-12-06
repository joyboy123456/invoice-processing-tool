"""Application configuration models and helpers."""

from __future__ import annotations

import os
from enum import Enum
from typing import Any, Callable, Dict, Mapping, Optional, Tuple, Type, Union

from pydantic import BaseModel, Field, validator


class OCRProvider(str, Enum):
    """Supported OCR providers."""

    TESSERACT = "tesseract"
    GOOGLE_VISION = "google_vision"
    AWS_TEXTRACT = "aws_textract"


class LLMProvider(str, Enum):
    """Supported LLM providers."""

    OPENAI = "openai"
    AZURE_OPENAI = "azure_openai"
    ANTHROPIC = "anthropic"
    LOCAL = "local"


class OCRConfig(BaseModel):
    """Configuration for OCR processing."""

    provider: OCRProvider = Field(
        default=OCRProvider.TESSERACT,
        description="OCR backend used to extract text from documents.",
    )
    language: str = Field(
        default="eng",
        description="Default language code for OCR processing.",
    )
    tessdata_path: Optional[str] = Field(
        default=None,
        description="Custom tessdata directory when running Tesseract locally.",
    )


class LLMConfig(BaseModel):
    """Configuration for large language model access."""

    provider: LLMProvider = Field(
        default=LLMProvider.OPENAI,
        description="Primary LLM provider used for invoice interpretation.",
    )
    model: str = Field(
        default="gpt-4o-mini",
        description="Model name to request from the selected provider.",
    )
    temperature: float = Field(
        default=0.1,
        ge=0.0,
        le=2.0,
        description="Sampling temperature for generative responses.",
    )
    max_tokens: int = Field(
        default=1024,
        gt=0,
        description="Maximum number of tokens for LLM responses.",
    )
    api_base_url: Optional[str] = Field(
        default=None,
        description="Optional override for provider-specific API base URL.",
    )

    @validator("model")
    def _strip_model(cls, value: str) -> str:  # noqa: D401
        """Ensure model names do not contain surrounding whitespace."""

        return value.strip()


class UIConfig(BaseModel):
    """Configuration options for the Streamlit UI."""

    default_invoice_path: Optional[str] = Field(
        default=None,
        description="Default path to the most recently processed invoice file.",
    )
    preferred_ocr_provider: OCRProvider = Field(
        default=OCRProvider.TESSERACT,
        description="Provider pre-selected in the UI dropdown.",
    )
    preferred_llm_provider: LLMProvider = Field(
        default=LLMProvider.OPENAI,
        description="LLM provider pre-selected in the UI dropdown.",
    )
    subsidy_amount: float = Field(
        default=0.0,
        description="Default subsidy amount to apply to invoice totals in the UI.",
    )
    currency_code: str = Field(
        default="USD",
        description="Default currency code to display in the UI.",
    )

    @validator("currency_code")
    def _upper_currency(cls, value: str) -> str:  # noqa: D401
        """Ensure currency codes are upper-case for display."""

        return value.upper()


class AppConfig(BaseModel):
    """Top-level application configuration."""

    ocr: OCRConfig = Field(default_factory=OCRConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    ui: UIConfig = Field(default_factory=UIConfig)

    @classmethod
    def default(cls) -> "AppConfig":
        """Return an AppConfig instance with default values."""

        return cls()


EnvValueCaster = Union[Type[Any], Callable[[str], Any]]
EnvMapping = Tuple[str, str, EnvValueCaster]

ENV_PREFIX = "EXPENSE_ASSISTANT_"
ENVIRONMENT_FIELDS: Dict[str, EnvMapping] = {
    "OCR_PROVIDER": ("ocr", "provider", OCRProvider),
    "OCR_LANGUAGE": ("ocr", "language", str),
    "OCR_TESSDATA_PATH": ("ocr", "tessdata_path", str),
    "LLM_PROVIDER": ("llm", "provider", LLMProvider),
    "LLM_MODEL": ("llm", "model", str),
    "LLM_TEMPERATURE": ("llm", "temperature", float),
    "LLM_MAX_TOKENS": ("llm", "max_tokens", int),
    "LLM_API_BASE_URL": ("llm", "api_base_url", str),
    "UI_DEFAULT_INVOICE_PATH": ("ui", "default_invoice_path", str),
    "UI_PREFERRED_OCR_PROVIDER": ("ui", "preferred_ocr_provider", OCRProvider),
    "UI_PREFERRED_LLM_PROVIDER": ("ui", "preferred_llm_provider", LLMProvider),
    "UI_SUBSIDY_AMOUNT": ("ui", "subsidy_amount", float),
    "UI_CURRENCY_CODE": ("ui", "currency_code", str),
}


def _cast_env_value(value: str, target: EnvValueCaster) -> Any:
    """Cast a raw string value from the environment to the target type."""

    if target is str:
        return value
    if target is int:
        return int(value)
    if target is float:
        return float(value)
    if target is bool:
        return value.strip().lower() in {"1", "true", "yes", "on"}
    if isinstance(target, type) and issubclass(target, Enum):
        normalized = value.strip().lower()
        for enum_item in target:  # type: ignore[arg-type]
            if enum_item.value.lower() == normalized:
                return enum_item
        return target(value)  # type: ignore[call-arg]
    if callable(target):
        return target(value)
    return value


def apply_env_overrides(
    config: AppConfig, environ: Optional[Mapping[str, str]] = None
) -> AppConfig:
    """Return a copy of ``config`` with any environment variable overrides applied."""

    environ = environ or os.environ
    data = config.dict()

    for env_key, (section, field_name, caster) in ENVIRONMENT_FIELDS.items():
        full_key = f"{ENV_PREFIX}{env_key}"
        if full_key in environ:
            raw_value = environ[full_key]
            section_dict = data.setdefault(section, {})
            section_dict[field_name] = _cast_env_value(raw_value, caster)

    return AppConfig(**data)


def load_from_dict(data: Optional[Mapping[str, Any]] = None) -> AppConfig:
    """Build an AppConfig from a mapping, applying defaults for missing sections."""

    if data is None:
        return AppConfig.default()

    merged: Dict[str, Any] = AppConfig.default().dict()
    for section, section_value in data.items():
        if isinstance(section_value, Mapping):
            merged_section = merged.setdefault(section, {})
            merged_section.update(section_value)
        else:
            merged[section] = section_value

    return AppConfig(**merged)


__all__ = [
    "AppConfig",
    "OCRConfig",
    "OCRProvider",
    "LLMConfig",
    "LLMProvider",
    "UIConfig",
    "apply_env_overrides",
    "load_from_dict",
]
