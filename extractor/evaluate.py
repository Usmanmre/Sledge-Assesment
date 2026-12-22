
"""
Evaluate extraction results against expected ground truth.

Usage:
    python evaluate.py results.json expected.json
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path
from typing import Any

OUTPUT_DIR = Path("outputs")
CONFIDENCE_THRESHOLD = 0.80

logger = logging.getLogger(__name__)


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[logging.StreamHandler(sys.stderr)],
    )


def load_json(path: Path) -> Any:
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    if not path.is_file():
        raise ValueError(f"Not a file: {path}")

    logger.info("Loading JSON: %s", path)

    with path.open(encoding="utf-8") as file:
        return json.load(file)


def save_json(filename: str, data: dict[str, Any]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_path = OUTPUT_DIR / f"{Path(filename).stem}.json"

    output_path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    logger.info("Saved extraction output: %s", output_path)


def evaluate(
    outputs: list[dict[str, Any]],
    expected: dict[str, dict[str, Any]],
) -> int:
    if len(outputs) != len(expected):
        raise ValueError(
            f"Document count mismatch: "
            f"{len(outputs)} results, {len(expected)} expected"
        )

    # Assumes CLI results follow sorted filename order.
    expected_files = sorted(expected)

    results = dict(zip(expected_files, outputs))

    total = 0
    correct = 0
    flagged = 0
    silent_errors = []

    logger.info("Starting evaluation of %d documents", len(expected))

    for filename, fields in expected.items():
        result = results[filename]

        logger.info("Evaluating document: %s", filename)

        save_json(filename, result)

        needs_review = result.get("needs_review", True)

        if needs_review:
            flagged += 1
            logger.warning(
                "Document requires human review: %s",
                filename,
            )

        for field_name, truth in fields.items():
            total += 1

            field = result.get(field_name, {})
            predicted = field.get("value")
            confidence = field.get("confidence", 0)

            if predicted == truth:
                correct += 1
                logger.debug(
                    "%s | %s: correct",
                    filename,
                    field_name,
                )
                continue

            logger.warning(
                "%s | %s: expected=%r, predicted=%r, confidence=%.2f",
                filename,
                field_name,
                truth,
                predicted,
                confidence,
            )

            if (
                confidence >= CONFIDENCE_THRESHOLD
                and not needs_review
            ):
                silent_errors.append(
                    f"{filename}: {field_name} "
                    f"expected {truth!r}, got {predicted!r}"
                )

    accuracy = correct / total * 100 if total else 0.0

    logger.info("=" * 55)
    logger.info("EVALUATION SUMMARY")
    logger.info("=" * 55)
    logger.info(
        "Field accuracy: %d/%d (%.2f%%)",
        correct,
        total,
        accuracy,
    )
    logger.info(
        "Documents sent to review: %d/%d",
        flagged,
        len(expected),
    )
    logger.info("Wrong and NOT flagged: %d", len(silent_errors))

    if silent_errors:
        logger.error("Unflagged extraction errors:")
        for error in silent_errors:
            logger.error("  %s", error)

    logger.info("Evaluation completed successfully.")

    return len(silent_errors)


def main(results_path: str, expected_path: str) -> int:
    configure_logging()

    try:
        outputs = load_json(Path(results_path))
        expected = load_json(Path(expected_path))

        if not isinstance(outputs, list):
            raise ValueError("Results file must contain a JSON array")

        if not isinstance(expected, dict):
            raise ValueError("Expected file must contain a JSON object")

        silent_errors = evaluate(outputs, expected)

        return 1 if silent_errors else 0

    except (FileNotFoundError, PermissionError, ValueError, json.JSONDecodeError) as error:
        logger.exception("Evaluation failed: %s", error)
        return 1

    except OSError:
        logger.exception("File operation failed")
        return 1


if __name__ == "__main__":
    if len(sys.argv) != 3:
        configure_logging()
        logger.error(
            "Usage: python evaluate.py results.json expected.json"
        )
        sys.exit(2)

    sys.exit(main(sys.argv[1], sys.argv[2]))
