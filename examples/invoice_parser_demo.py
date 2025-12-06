"""Example usage of the invoice parser."""

from invoice import InvoiceParser
from llm.client import ChatCompletionClient
from llm.prompts import build_invoice_prompt

# Demonstration code - in real usage, configure the client with actual API credentials.

def run_demo(ocr_text: str):
    """Run the invoice parser demo."""
    client = ChatCompletionClient(
        base_url="https://api.openai.com/v1",
        model="gpt-4o-mini",
        api_key="YOUR_API_KEY",
    )
    parser = InvoiceParser(client=client)
    result = parser.parse(ocr_text)
    print("Invoice Extraction Result:\n", result.extraction.json(indent=2))


if __name__ == "__main__":
    sample_text = "供应商：上海科技有限公司 发票号 12345 总金额 110.00"
    run_demo(sample_text)
