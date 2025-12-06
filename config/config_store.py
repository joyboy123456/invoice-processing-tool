"""Persistent configuration storage and access helpers."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

from config.config_model import AppConfig, apply_env_overrides, load_from_dict

DEFAULT_CONFIG_DIR = Path.home() / ".expense-assistant"
DEFAULT_CONFIG_PATH = DEFAULT_CONFIG_DIR / "config.json"


def ensure_config_directory(config_dir: Optional[Path] = None) -> Path:
    """Ensure the configuration directory exists, creating it if needed.

    Args:
        config_dir: Optional custom directory. If None, uses the default.

    Returns:
        The resolved config directory path.
    """

    directory = config_dir or DEFAULT_CONFIG_DIR
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def get_config_path(config_dir: Optional[Path] = None) -> Path:
    """Get the path to the configuration file.

    Args:
        config_dir: Optional custom directory. If None, uses the default.

    Returns:
        The full path to config.json.
    """

    directory = ensure_config_directory(config_dir)
    return directory / "config.json"


def read_config(
    config_path: Optional[Path] = None,
    apply_env: bool = True,
) -> AppConfig:
    """Read and parse the configuration file.

    If the config file does not exist, returns the default configuration.
    If ``apply_env`` is True, environment variable overrides will be applied.

    Args:
        config_path: Optional custom file path. If None, uses the default.
        apply_env: Whether to apply environment variable overrides.

    Returns:
        Fully parsed AppConfig instance.
    """

    path = config_path or get_config_path()
    if not path.exists():
        config = AppConfig.default()
    else:
        try:
            with path.open("r", encoding="utf-8") as f:
                data = json.load(f)
            config = load_from_dict(data)
        except Exception:
            config = AppConfig.default()

    if apply_env:
        config = apply_env_overrides(config)

    return config


def write_config(
    config: AppConfig,
    config_path: Optional[Path] = None,
) -> Path:
    """Write the configuration to disk.

    Args:
        config: The AppConfig instance to persist.
        config_path: Optional custom file path. If None, uses the default.

    Returns:
        The path where the config was written.
    """

    path = config_path or get_config_path()
    ensure_config_directory(path.parent)

    with path.open("w", encoding="utf-8") as f:
        json.dump(config.dict(), f, indent=2)

    return path


def update_config_field(
    section: str,
    field: str,
    value: Any,
    config_path: Optional[Path] = None,
) -> AppConfig:
    """Update a single field in the configuration and persist the change.

    Args:
        section: The top-level section name (e.g., "ocr", "llm", "ui").
        field: The field name within the section.
        value: The new value to assign.
        config_path: Optional custom file path. If None, uses the default.

    Returns:
        The updated AppConfig instance.
    """

    config = read_config(config_path, apply_env=False)
    config_dict = config.dict()
    section_dict = config_dict.setdefault(section, {})
    section_dict[field] = value

    updated_config = AppConfig(**config_dict)
    write_config(updated_config, config_path)
    return updated_config


def reset_to_defaults(config_path: Optional[Path] = None) -> AppConfig:
    """Reset the configuration file to default values.

    Args:
        config_path: Optional custom file path. If None, uses the default.

    Returns:
        The newly written default AppConfig instance.
    """

    config = AppConfig.default()
    write_config(config, config_path)
    return config


def get_config_as_dict(
    config_path: Optional[Path] = None,
    apply_env: bool = True,
) -> Dict[str, Any]:
    """Read the configuration and return it as a dictionary.

    Args:
        config_path: Optional custom file path. If None, uses the default.
        apply_env: Whether to apply environment variable overrides.

    Returns:
        Dictionary representation of the configuration.
    """

    config = read_config(config_path, apply_env)
    return config.dict()


__all__ = [
    "ensure_config_directory",
    "get_config_path",
    "read_config",
    "write_config",
    "update_config_field",
    "reset_to_defaults",
    "get_config_as_dict",
    "DEFAULT_CONFIG_DIR",
    "DEFAULT_CONFIG_PATH",
]
