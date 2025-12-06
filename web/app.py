"""Streamlit application entrypoint for the Expense Assistant UI."""

from __future__ import annotations

import streamlit as st

from config.config_store import read_config


def main() -> None:
    """Render the Streamlit user interface."""

    st.set_page_config(page_title="Expense Assistant", page_icon="🧾")
    st.title("Expense Assistant")
    st.caption("Interact with OCR and LLM powered invoice insights.")

    config = read_config()

    st.subheader("Current Configuration")
    st.json(config.dict())

    st.info(
        "Use the FastAPI backend or environment variables to modify configuration values."
    )


if __name__ == "__main__":
    main()
