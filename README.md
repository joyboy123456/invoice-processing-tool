# Invoice OCR Pipeline

A flexible OCR pipeline for invoice document ingestion with multiple provider support.

## Features

- **Abstract Provider Interface**: Extensible OCR provider abstraction (`OCRProvider`)
- **Dummy Provider**: Deterministic stub provider for testing/demo without external dependencies
- **Deepseek Provider**: HTTP-based integration with Deepseek OCR API via httpx
- **PDF Support**: Multi-page PDF text extraction using PyPDF2
- **Image Support**: Image handling and metadata extraction via Pillow
- **Fallback Extraction**: Automatic fallback to simple text extraction on OCR provider errors
- **Document Ingestion**: Multi-file upload helper with file validation and UUID assignment

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Basic Ingestion Script

```bash
# Using dummy provider (no credentials required)
python scripts/ingest_documents.py sample.pdf sample.jpg --provider dummy

# Using Deepseek provider (requires API credentials)
export DEEPSEEK_API_KEY=your_api_key_here
python scripts/ingest_documents.py invoice.pdf --provider deepseek
```

### Programmatic Usage

```python
from ingestion import DocumentIngestionHelper, UploadedFile
from ocr.dummy import DummyOCRProvider

# Initialize provider and helper
provider = DummyOCRProvider()
helper = DocumentIngestionHelper(provider)

# Load files
uploads = [
    UploadedFile.from_path("invoice.pdf"),
    UploadedFile.from_path("receipt.jpg"),
]

# Ingest documents
documents = helper.ingest(uploads)

# Access extracted text
for doc in documents:
    print(f"{doc.filename}: {len(doc.pages)} pages")
    print(doc.text[:200])
```

## Configuration

### Deepseek Provider

Set the following environment variables:

- `DEEPSEEK_API_KEY`: API key for authentication (required)
- `DEEPSEEK_BASE_URL`: Base API URL (default: `https://api.deepseek.com`)
- `DEEPSEEK_OCR_MODEL`: Model name (default: `invoice-ocr`)

## Architecture

### Components

- `ocr/base.py`: Abstract provider interface and data models
- `ocr/dummy.py`: Deterministic stub provider
- `ocr/deepseek.py`: Deepseek API integration
- `ocr/utils.py`: PDF/image utilities and simple text extraction
- `ocr/processing.py`: Provider fallback logic
- `ingestion/ingest.py`: Document ingestion helper
- `models.py`: InvoiceDocument data model

### Supported File Types

- PDF (`.pdf`)
- JPEG (`.jpg`, `.jpeg`)
- PNG (`.png`)

## Testing

The dummy provider produces deterministic output based on file content hash, making it ideal for:

- Unit tests
- Integration tests
- Demonstrations
- Development without external API credentials
