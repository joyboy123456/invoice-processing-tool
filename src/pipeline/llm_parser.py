import json
import re
from dataclasses import dataclass
from decimal import Decimal
from typing import List


@dataclass
class ParsedRecord:
    """Represents a single parsed item from an LLM response."""

    description: str
    amount: Decimal


def extract_json_from_response(response: str) -> str:
    """Extract valid JSON from an LLM response that may contain extra text.

    Looks for JSON array/object patterns and returns the first valid JSON found.
    Raises ValueError if no valid JSON is found in the response.
    """
    response = response.strip()

    # Try parsing the response directly first
    try:
        json.loads(response)
        return response
    except json.JSONDecodeError:
        pass

    # Look for JSON array or object patterns
    patterns = [
        r"\[.*\]",  # Array
        r"\{.*\}",  # Object
    ]

    for pattern in patterns:
        match = re.search(pattern, response, re.DOTALL)
        if match:
            candidate = match.group(0)
            try:
                json.loads(candidate)
                return candidate
            except json.JSONDecodeError:
                continue

    raise ValueError(f"No valid JSON found in response: {response[:100]}...")


def parse_llm_response(response: str) -> List[ParsedRecord]:
    """Parse LLM response into structured records.

    Expects a JSON array where each element has 'description' and 'amount' fields.
    The amount is parsed as a Decimal to preserve precision.
    """
    json_str = extract_json_from_response(response)
    data = json.loads(json_str)

    if not isinstance(data, list):
        raise ValueError(f"Expected a list, got {type(data).__name__}")

    records: List[ParsedRecord] = []
    for item in data:
        if not isinstance(item, dict):
            raise ValueError(f"Expected dict in list, got {type(item).__name__}")

        description = item.get("description", "")
        amount = item.get("amount")

        if amount is None:
            raise ValueError(f"Missing 'amount' in item: {item}")

        # Parse amount as Decimal to preserve precision
        amount_decimal = Decimal(str(amount))

        records.append(ParsedRecord(description=description, amount=amount_decimal))

    return records
