#!/usr/bin/env python3
import logging
import sys
from pathlib import Path

from config import DeepSeekConfig
from ocr.deepseek import DeepSeekOCRClient, DeepSeekError

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

logger = logging.getLogger(__name__)


def main():
    if len(sys.argv) < 2:
        print("Usage: python example_cli.py <file1> [file2] [file3] ...")
        print("Example: python example_cli.py receipt1.pdf receipt2.jpg")
        sys.exit(1)

    config = DeepSeekConfig()
    ok, reason = config.validate()
    if not ok:
        print(f"Configuration error: {reason}")
        print("Please set DEEPSEEK_API_KEY and DEEPSEEK_OCR_ENDPOINT environment variables")
        sys.exit(1)

    client = DeepSeekOCRClient(config)

    file_paths = sys.argv[1:]
    print(f"Processing {len(file_paths)} files...")

    for file_path_str in file_paths:
        file_path = Path(file_path_str)
        if not file_path.exists():
            print(f"❌ {file_path}: File not found")
            continue

        try:
            with open(file_path, "rb") as f:
                result = client.extract_text(f, filename=file_path.name)
                print(f"\n✅ {file_path.name} - {len(result.pages)} pages")
                print("=" * 60)
                print(result.full_text)
                print("=" * 60)
        except DeepSeekError as exc:
            print(f"❌ {file_path.name}: {exc}")
            logger.exception("OCR failed for %s", file_path.name)
        except Exception as exc:
            print(f"❌ {file_path.name}: Unexpected error: {exc}")
            logger.exception("Unexpected error for %s", file_path.name)


if __name__ == "__main__":
    main()
