"""FastAPI entrypoint for the Expense Assistant backend."""

from __future__ import annotations

from fastapi import FastAPI

from config.config_model import AppConfig
from config.config_store import read_config, write_config

app = FastAPI(title="Expense Assistant API", version="0.1.0")


@app.on_event("startup")
def load_initial_config() -> None:
    """Load configuration when the application starts."""

    app.state.config = read_config()


@app.get("/health")
def healthcheck() -> dict[str, str]:
    """Simple health check endpoint."""

    return {"status": "ok"}


@app.get("/config", response_model=AppConfig)
def get_config() -> AppConfig:
    """Return the current application configuration."""

    config = read_config()
    app.state.config = config
    return config


@app.post("/config", response_model=AppConfig)
def update_config(config: AppConfig) -> AppConfig:
    """Persist a new application configuration."""

    write_config(config)
    updated = read_config()
    app.state.config = updated
    return updated
