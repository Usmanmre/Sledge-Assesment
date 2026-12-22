
from __future__ import annotations

import logging
import math
from datetime import datetime
from typing import Any

from .schemas import ChangeOrderExtraction

logger = logging.getLogger(__name__)

CONFIDENCE_THRESHOLD = 0.80

STRING_FIELDS = {
    "project_name",
    "contract_number",
    "change_order_number",
    "date",
    "requested_by",
    "description",
    "approval_status",
}


def validate_extraction(
    data: dict[str, Any],
) -> tuple[dict[str, Any], list[str]]:
    """
    Validate extracted data against the Pydantic schema
    and construction change-order business rules.

    Returns validated JSON data and a list of validation issues.
    """

    # 1. Validate structure and field definitions.
    extraction = ChangeOrderExtraction.model_validate(data)
    result = extraction.model_dump()

    errors: list[str] = []

    # 2. Validate individual fields.
    for field_name in STRING_FIELDS | {
        "amount",
        "schedule_impact_days",
    }:
        field = result[field_name]
        value = field["value"]
        confidence = field["confidence"]

        if confidence < CONFIDENCE_THRESHOLD:
            errors.append(
                f"{field_name}: confidence below {CONFIDENCE_THRESHOLD}"
            )

        if value is None:
            errors.append(f"{field_name}: value is missing")
            continue

        if field_name in STRING_FIELDS and not isinstance(value, str):
            errors.append(f"{field_name}: expected a string")

        if field_name == "date":
            try:
                datetime.strptime(value, "%Y-%m-%d")
            except ValueError:
                errors.append(
                    "date: expected a valid date in YYYY-MM-DD format"
                )

        if field_name == "amount":
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                errors.append("amount: expected a numeric value")
            elif not math.isfinite(value):
                errors.append("amount: value must be finite")

        if field_name == "schedule_impact_days":
            if isinstance(value, bool) or not isinstance(value, int):
                errors.append("schedule_impact_days: expected an integer")

    # 3. Preserve the LLM review flag and apply deterministic review rules.
    needs_review = extraction.needs_review or bool(errors)

    result["needs_review"] = needs_review

    if errors:
        logger.warning("Validation issues: %s", "; ".join(errors))

    if needs_review:
        logger.warning("Document flagged for manual review")
    else:
        logger.info("Document passed validation")

    return result, errors
