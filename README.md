# OCR → LLM → Excel Pipeline Demo

This repository contains a minimal example of running a pipeline that includes:

1. OCR extraction (dummy implementation)
2. LLM parsing (mocked response handler)
3. Data summarization
4. Excel export

## Getting Started

Setup the virtual environment and install dependencies:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -e .[dev]
```

Run the test suite:

```bash
pytest
```

## Demo Script

Generate a sample Excel report using the mock pipeline:

```bash
python demo_pipeline.py
```

The output file will be `demo_output.xlsx` in the project root.
