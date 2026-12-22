
from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from pathlib import Path

from .ingest import extract_document, iter_supported_files
from .llm import extract_change_order
from .schemas import to_output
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
    parser.add_argument(
        "input",
        type=Path,
        help="PDF file or directory",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("outputs"),
        help="Directory for JSON output files (default: outputs)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    configure_logging()

    args = build_parser().parse_args(argv)

    input_path = args.input.expanduser()
    output_dir = args.output_dir.expanduser()

    start_time = time.perf_counter()

    logger.info("Starting extraction: %s", input_path)

    # Identify input documents.
    if input_path.is_dir():
        paths = list(iter_supported_files(input_path))
    elif input_path.is_file():
        paths = [input_path]
    else:
        logger.error("Input path does not exist: %s", input_path)
        return 1

    if not paths:
        logger.error("No supported files in %s", input_path)
        return 1

    results = []
    failed = 0

    # Extract and validate each document.
    for index, path in enumerate(paths, start=1):
        logger.info(
            "Processing %d/%d: %s",
            index,
            len(paths),
            path.name,
        )

        try:
            document = extract_document(path)

            if not document.text.strip():
                raise ValueError(
                    "No extractable text (scanned document?)"
                )

            result = extract_change_order(document.text)

            validated, _ = validate_extraction(
                result.model_dump(),
                document.pages,
            )

            if document.empty_pages:
                validated["needs_review"] = True
                validated["review_reasons"]["document"] = [
                    f"pages without text: {list(document.empty_pages)}"
                ]

            results.append({
                "file": path.name,
                **validated,
            })

        except Exception as error:
            failed += 1

            logger.exception("Failed to process %s", path.name)

            results.append({
                "file": path.name,
                "needs_review": True,
                "error": str(error),
            })

    # Convert results while preserving filenames.
    outputs = []

    for result in results:
        filename = result["file"]
        output = to_output(result)

        outputs.append({
            "file": filename,
            **output,
        })

    # Create output directory.
    output_dir.mkdir(parents=True, exist_ok=True)

    # Save one JSON file per document.
    for item in outputs:
        filename = Path(item["file"]).stem + ".json"
        output_file = output_dir / filename

        # Exclude filename from individual JSON.
        json_data = {
            key: value
            for key, value in item.items()
            if key != "file"
        }

        output_file.write_text(
            json.dumps(
                json_data,
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        logger.info("Saved output: %s", output_file)

    # Preserve terminal JSON output.
    payload = outputs[0] if input_path.is_file() else outputs

    print(
        json.dumps(
            payload,
            indent=2,
            ensure_ascii=False,
        )
    )

    # Final execution summary.
    logger.info(
        "Done | Failed: %d | Needs review: %d | Time: %.2fs",
        failed,
        sum(r["needs_review"] for r in results),
        time.perf_counter() - start_time,
    )

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
