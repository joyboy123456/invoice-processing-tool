# LLM-Based Invoice Parser Guide

## Overview

This module provides LLM-powered parsing of Chinese invoice OCR text into structured data models with automatic validation and numeric precision handling.

## Key Components

### 1. LLM Client (`llm/client.py`)

OpenAI-compatible HTTP client for chat completions using `httpx`.

**Features:**
- Configurable `base_url`, `model`, and `api_key`
- Comprehensive request/response logging
- Automatic retry with exponential backoff for transient errors (429, 500+)
- Context manager support for resource cleanup

**Example:**
```python
from llm import ChatCompletionClient, ChatMessage

client = ChatCompletionClient(
    base_url="https://api.openai.com/v1",
    model="gpt-4o-mini",
    api_key="your-api-key",
    max_retries=3,
)

messages = [
    ChatMessage(role="system", content="You are a helpful assistant."),
    ChatMessage(role="user", content="Hello!"),
]

response = client.create_completion(messages)
print(response)

client.close()
```

### 2. Prompts (`llm/prompts.py`)

Fixed prompt templates for Chinese invoice extraction.

**Features:**
- Chinese-language system prompt with strict JSON output instructions
- Predefined schema for invoice structure
- Helper function to build complete message list

**Example:**
```python
from llm.prompts import build_invoice_prompt

ocr_text = "供应商：上海科技有限公司 ..."
messages = build_invoice_prompt(ocr_text)
```

### 3. Invoice Models (`invoice/models.py`)

Pydantic models with automatic type coercion and validation.

**Models:**
- `VendorInfo`: Vendor name, address, tax ID
- `LineItem`: Item description, quantity, unit price, line total
- `InvoiceExtraction`: Complete invoice with vendor, dates, items, totals

**Features:**
- `parse_decimal()`: Converts strings, ints, floats to Decimal with 2-decimal rounding
- Handles comma separators (e.g., "1,234.56")
- Automatic currency normalization to uppercase
- `format_currency()`: Pretty-prints amounts with currency symbols

**Example:**
```python
from decimal import Decimal
from invoice.models import LineItem, parse_decimal

# Automatic numeric coercion
item = LineItem(
    description="技术服务",
    quantity="10",
    unit_price="99.99",
    line_total="999.90"
)
assert item.quantity == Decimal("10.00")
assert item.unit_price == Decimal("99.99")

# Manual parsing
amount = parse_decimal("1,234.56")
assert amount == Decimal("1234.56")
```

### 4. Invoice Parser (`invoice/parser.py`)

Main orchestrator that coordinates LLM calls and JSON extraction.

**Features:**
- Sends OCR text to LLM via the client
- Extracts JSON from responses even when surrounded by explanatory text or markdown
- Handles nested braces and string literals correctly
- Validates extracted data against Pydantic schemas
- Raises descriptive errors:
  - `JSONExtractionError`: No JSON found or malformed JSON
  - `JSONValidationError`: JSON doesn't match schema

**Example:**
```python
from invoice import InvoiceParser
from llm import ChatCompletionClient

client = ChatCompletionClient(
    base_url="https://api.openai.com/v1",
    model="gpt-4o-mini",
    api_key="your-api-key",
)

parser = InvoiceParser(client)

try:
    result = parser.parse("供应商：上海科技有限公司 ...")
    print(f"Total: {result.extraction.total}")
    print(f"Items: {len(result.extraction.items)}")
except JSONExtractionError as e:
    print(f"Could not extract JSON: {e}")
except JSONValidationError as e:
    print(f"Invalid invoice structure: {e}")
finally:
    client.close()
```

## Error Handling

### Retryable Errors
The LLM client automatically retries:
- HTTP 429 (rate limit)
- HTTP 500+ (server errors)
- Network errors (timeout, connection)

Default: 3 retries with exponential backoff (1.5^attempt seconds)

### Parser Errors
- `InvoiceParserError`: Base class for all parser errors
- `JSONExtractionError`: Cannot find or decode JSON
- `JSONValidationError`: JSON structure doesn't match schema

## Testing

### Unit Tests
```bash
pytest tests/test_invoice_parser.py
pytest tests/test_models.py
```

### Edge Case Demonstrations
```bash
python3 examples/test_edge_cases.py
```

This demonstrates:
- JSON wrapped in markdown code blocks
- Responses with no JSON content
- Invalid JSON syntax handling
- Schema validation failures
- Numeric string coercion
- Extra explanatory text around JSON

## Configuration

The parser can be configured via the application config system:

```python
from config.config_store import read_config
from llm import create_client_from_config

config = read_config()
client = create_client_from_config(
    base_url=config.llm.api_base_url or "https://api.openai.com/v1",
    model=config.llm.model,
    api_key=None,  # Set from environment
    timeout=60.0,
)
```

## Logging

All components use Python's `logging` module:
- `llm.client`: INFO logs for requests/responses, DEBUG for payloads
- `invoice.parser`: DEBUG logs for parsing steps, ERROR for failures

Configure logging in your application:
```python
import logging

logging.basicConfig(level=logging.INFO)
logging.getLogger("llm.client").setLevel(logging.DEBUG)
```

## Best Practices

1. **Always use context managers** for the client:
   ```python
   with ChatCompletionClient(...) as client:
       parser = InvoiceParser(client)
       result = parser.parse(text)
   ```

2. **Handle errors gracefully**:
   ```python
   try:
       result = parser.parse(ocr_text)
   except JSONExtractionError:
       # Retry with different prompt or mark for manual review
       pass
   except JSONValidationError as e:
       # Log validation errors for analysis
       logger.error("Schema mismatch: %s", e)
   ```

3. **Validate totals**:
   ```python
   calculated = result.extraction.calculate_totals()
   if abs(calculated - result.extraction.total) > Decimal("0.01"):
       logger.warning("Total mismatch: calculated=%s, declared=%s", 
                      calculated, result.extraction.total)
   ```

4. **Set appropriate timeouts** for your use case:
   - Fast responses: 30s timeout
   - Complex invoices: 60-90s timeout

5. **Monitor retry rates** to detect API issues early
