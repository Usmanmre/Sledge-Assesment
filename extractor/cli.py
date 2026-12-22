
from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from pathlib import Path

from .ingest import extract_directory, extract_document
from .llm import extract_change_order
from .validation import validate_extraction

logger = logging.getLogger(__name__)


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        stream=sys.stderr,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Extract structured change-order data from documents."
    )
    parser.add_argument("input", type=Path, help="PDF file or directory")
    return parser


def main(argv: list[str] | None = None) -> int:
    configure_logging()
    args = build_parser().parse_args(argv)
    input_path = args.input.expanduser()

    start_time = time.perf_counter()

    logger.info("Starting extraction: %s", input_path)

    try:
        if input_path.is_dir():
            documents = extract_directory(input_path)
        elif input_path.is_file():
            documents = [extract_document(input_path)]
        else:
            logger.error("Input path does not exist: %s", input_path)
            return 1

        logger.info("Found %d document(s)", len(documents))

        results = []
        failed = 0
        review_count = 0

        for index, document in enumerate(documents, start=1):
            logger.info(
                "Processing document %d/%d: %s",
                index,
                len(documents),
                document.source,
            )

            try:
                result = extract_change_order(document.text)

                validated_result, validation_errors = validate_extraction(
                    result.model_dump()
                )

                results.append(validated_result)

                logger.info(
                    "Successfully extracted document %d/%d",
                    index,
                    len(documents),
                )

                if validated_result["needs_review"]:
                    review_count += 1
                    logger.warning(
                        "Document %d requires manual review (%d validation issue(s))",
                        index,
                        len(validation_errors),
                    )

            except Exception:
                failed += 1
                logger.exception(
                    "Failed to process document %d/%d",
                    index,
                    len(documents),
                )

        print(json.dumps(results, indent=2, ensure_ascii=False))

        elapsed = time.perf_counter() - start_time

        logger.info(
            "Extraction completed | Success: %d | Failed: %d | Needs review: %d | Time: %.2fs",
            len(results),
            failed,
            review_count,
            elapsed,
        )

        return 1 if failed else 0

    except Exception:
        logger.exception("Extraction pipeline failed")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
