"""Fixed invoice parsing prompts for LLM extraction."""

from __future__ import annotations

from typing import List

from .client import ChatMessage


JSON_OUTPUT_SCHEMA = """{
  "vendor": {
    "name": "开票抬头或公司名称",
    "address": "注册地址或地址，不确定可留空",
    "tax_id": "纳税人识别号，不确定可留空"
  },
  "invoice_number": "发票号码或单号",
  "invoice_date": "开票日期，格式 YYYY-MM-DD 或留空",
  "currency": "币种代码，例如 CNY",
  "subtotal": "税前金额",
  "tax": "税额",
  "total": "含税总金额",
  "items": [
    {
      "description": "商品或服务描述",
      "quantity": "数量",
      "unit_price": "单价",
      "line_total": "行小计"
    }
  ],
  "notes": "备注信息，可留空"
}"""


INVOICE_PARSING_SYSTEM_PROMPT = """你是一名资深中文发票解析助理。请严格按照以下要求工作：

1. 精读用户提供的 OCR 文本，识别发票中的关键信息。
2. 按照给定的 JSON 结构提取信息，字段含义如上所示。
3. 所有数值必须为字符串格式（例如 "123.45"），即使 OCR 中显示为整数。
4. 如果字段缺失或不确定，请使用空字符串 "" 表示。
5. 严禁返回额外的说明文字、代码块标记或 Markdown，只能返回合法 JSON。
6. 确保输出 JSON 语法正确，可直接被机器解析。
"""


INVOICE_PARSING_USER_TEMPLATE = """请从以下 OCR 文本中提取发票信息，严格按指定 JSON 结构返回：

{ocr_text}
"""


def build_invoice_prompt(ocr_text: str) -> List[ChatMessage]:
    """Build the complete chat message list for invoice parsing."""

    system_message = ChatMessage(role="system", content=INVOICE_PARSING_SYSTEM_PROMPT)
    schema_message = ChatMessage(role="system", content=f"目标 JSON 模型:\n{JSON_OUTPUT_SCHEMA}")
    user_message = ChatMessage(role="user", content=INVOICE_PARSING_USER_TEMPLATE.format(ocr_text=ocr_text))
    return [system_message, schema_message, user_message]
