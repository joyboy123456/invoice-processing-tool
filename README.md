# Expense Assistant

An intelligent invoice processing system that uses OCR and LLM technologies to extract and interpret expense data from invoice images.

## Project Structure

```
.
├── config/          # Configuration management
├── ocr/             # OCR processing module
├── llm/             # LLM integration module
├── invoice/         # Invoice processing and data models
├── exporter/        # Export functionality for processed data
├── web/             # Streamlit web UI
├── utils/           # Shared utility functions
├── main.py          # FastAPI backend entrypoint
└── requirements.txt # Python dependencies
```

## Installation

### Prerequisites

- Python 3.10 or higher
- pip

### Setup

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd <repository-name>
   ```

2. Create and activate a virtual environment (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Application

### FastAPI Backend

The FastAPI backend provides RESTful API endpoints for configuration management and will serve as the core processing engine.

**Development mode with auto-reload:**
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Production mode:**
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

The API will be available at `http://localhost:8000`. You can access:
- API documentation (Swagger UI): `http://localhost:8000/docs`
- Alternative API documentation (ReDoc): `http://localhost:8000/redoc`
- Health check endpoint: `http://localhost:8000/health`
- Configuration endpoint: `http://localhost:8000/config`

### Streamlit Web UI

The Streamlit UI provides an interactive interface for uploading invoices, configuring processing options, and viewing results.

**Run the Streamlit app:**
```bash
streamlit run web/app.py
```

The web interface will open automatically in your browser at `http://localhost:8501`.

## Configuration

The application uses a JSON configuration file stored at `~/.expense-assistant/config.json`. This file is automatically created with default values on first run.

### Configuration Sections

**OCR Configuration:**
- `provider`: OCR backend (tesseract, google_vision, aws_textract)
- `language`: Language code for OCR processing (default: "eng")
- `tessdata_path`: Custom tessdata directory for Tesseract

**LLM Configuration:**
- `provider`: LLM provider (openai, azure_openai, anthropic, local)
- `model`: Model name to use (default: "gpt-4o-mini")
- `temperature`: Sampling temperature (0.0 - 2.0)
- `max_tokens`: Maximum response tokens
- `api_base_url`: Optional custom API base URL

**UI Configuration:**
- `default_invoice_path`: Default path for invoice files
- `preferred_ocr_provider`: Pre-selected OCR provider in UI
- `preferred_llm_provider`: Pre-selected LLM provider in UI
- `subsidy_amount`: Default subsidy amount for calculations
- `currency_code`: Default currency code (default: "USD")

### Environment Variable Overrides

You can override any configuration value using environment variables with the `EXPENSE_ASSISTANT_` prefix:

```bash
export EXPENSE_ASSISTANT_OCR_PROVIDER=google_vision
export EXPENSE_ASSISTANT_LLM_PROVIDER=anthropic
export EXPENSE_ASSISTANT_LLM_MODEL=claude-3-sonnet
export EXPENSE_ASSISTANT_UI_SUBSIDY_AMOUNT=50.0
```

### API Endpoints

**GET /health**
- Returns service health status

**GET /config**
- Returns current configuration as JSON

**POST /config**
- Updates configuration (accepts full AppConfig JSON)
- Persists changes to disk

## Development

### Code Organization

- **config/**: Configuration models (Pydantic) and persistent storage helpers
- **ocr/**: OCR provider implementations and text extraction logic
- **llm/**: LLM provider integrations and prompt engineering
- **invoice/**: Invoice data models and processing workflows
- **exporter/**: Export formats (CSV, JSON, Excel, etc.)
- **web/**: Streamlit UI components and pages
- **utils/**: Shared utilities and helper functions

### Testing Configuration

You can test the configuration system using Python:

```python
from config.config_store import read_config, write_config, update_config_field

# Read current configuration
config = read_config()
print(config.dict())

# Update a specific field
config = update_config_field("ui", "subsidy_amount", 75.0)

# Reset to defaults
from config.config_store import reset_to_defaults
config = reset_to_defaults()
```

## License

[Add your license information here]

## Contributing

[Add contribution guidelines here]
