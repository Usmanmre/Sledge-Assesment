
from __future__ import annotations

import logging
import re
from datetime import datetime
from typing import Any

from .schemas import ChangeOrderExtraction

logger = logging.getLogger(__name__)

CONFIDENCE_THRESHOLD = 0.80
FLAGGED_CONFIDENCE = 0.5

NON_FIELDS = {"amounts", "needs_review", "review_reasons"}
ID_FIELDS = {"contract_number", "change_order_number"}

NEGATIVE = re.compile(
    r"\(\s*\$?\s*[\d,.]+\s*\)"
    r"|(?<![\w-])-\s?\$?\s?\d"
    r"|\$\s?-"
    r"|\b(deduct|credit|decrease|reduc)",
    re.IGNORECASE,
)

APPROVED = re.compile(
    r"\b(approved|may proceed)\b",
    re.IGNORECASE,
)


def normalize(text: str) -> str:
    """Normalize whitespace and case for evidence comparison."""
    return " ".join(text.split()).lower()


def numbers_in(text: str) -> set[float]:
    """Extract numeric values from document text."""
    text = re.sub(r"(?<=\d)\s+(?=[.,]\d)", "", text)

    return {
        float(number.replace(",", ""))
        for number in re.findall(r"\d[\d,]*(?:\.\d+)?", text)
    }


def on_page(
    quote: str | None,
    page: int | None,
    pages: list[str] | tuple[str, ...],
) -> bool:
    """Check whether supporting evidence exists on the stated page."""
    if not quote or page is None:
        return False

    if not 1 <= page <= len(pages):
        return False

    return normalize(quote) in normalize(pages[page - 1])


def dates_in(text: str) -> set[str]:
    """Extract supported date formats and normalize to ISO dates."""
    patterns = [
        (r"\b\d{4}-\d{1,2}-\d{1,2}\b", ["%Y-%m-%d"]),
        (
            r"\b\d{1,2}/\d{1,2}/\d{2,4}\b",
            ["%m/%d/%Y", "%m/%d/%y"],
        ),
        (
            r"\b[A-Za-z]{3,9}\.? \d{1,2}, \d{4}\b",
            ["%B %d, %Y", "%b %d, %Y", "%b. %d, %Y"],
        ),
    ]

    found = set()

    for pattern, formats in patterns:
        for match in re.findall(pattern, text):
            for date_format in formats:
                try:
                    parsed = datetime.strptime(match, date_format)
                    found.add(parsed.date().isoformat())
                    break
                except ValueError:
                    continue

    return found


def alphanumeric(text: str) -> str:
    """Remove punctuation and spaces from identifiers."""
    return re.sub(r"[^a-z0-9]", "", text.lower())


def wrong_sign(value: float, quote: str) -> bool:
    """Check whether the extracted amount sign contradicts evidence."""
    return value != 0 and (value < 0) != bool(NEGATIVE.search(quote))


def check_amount(
    value: float,
    amounts: list[dict[str, Any]],
    text: str,
) -> list[str]:
    """Validate amount evidence and financial reconciliation."""

    def by_role(role: str) -> set[float]:
        return {
            amount["value"]
            for amount in amounts
            if amount.get("role") == role
            and isinstance(amount.get("value"), (int, float))
            and not isinstance(amount.get("value"), bool)
        }

    issues = []

    if abs(value) not in numbers_in(text):
        issues.append("not found in document")

    change_amounts = by_role("change")

    if len({abs(v) for v in change_amounts | {value}}) > 1:
        issues.append("conflicting change amounts")

    prior = by_role("prior_total")
    revised = by_role("revised_total")

    if len(prior) == 1 and len(revised) == 1:
        difference = min(revised) - min(prior)

        if abs(difference - value) > 0.01:
            issues.append("totals do not reconcile")

    return issues


def validate_extraction(
    data: dict[str, Any],
    pages: list[str] | tuple[str, ...],
) -> tuple[dict[str, Any], dict[str, list[str]]]:
    """Validate extracted fields against source evidence and business rules."""

    result = ChangeOrderExtraction.model_validate(data).model_dump()

    text = "\n".join(pages)

    # Only use financial evidence that appears on its stated page.
    amounts = [
        amount
        for amount in result.get("amounts", [])
        if on_page(amount.get("quote"), amount.get("page"), pages)
    ]

    reasons: dict[str, list[str]] = {}

    logger.info("Starting extraction validation")

    for name, field in result.items():
        if name in NON_FIELDS:
            continue

        value = field["value"]
        quote = field.get("quote") or ""
        issues = []

        confidence = field.get("confidence", 0.0)

        if not isinstance(confidence, (int, float)) or isinstance(confidence, bool) or not 0 <= confidence <= 1:
            issues.append("invalid confidence score")
            confidence = 0.0

        if value is None:
            issues.append("missing")

        else:
            if not on_page(quote, field.get("page"), pages):
                issues.append("evidence not found on the stated page")

            if name == "date":
                try:
                    datetime.strptime(value, "%Y-%m-%d")
                except (ValueError, TypeError):
                    issues.append("not a valid YYYY-MM-DD date")

                if value not in dates_in(quote):
                    issues.append("date does not match evidence")

            elif name in ID_FIELDS:
                if not alphanumeric(value) or (
                    alphanumeric(value) not in alphanumeric(quote)
                ):
                    issues.append("value not in its evidence")

            elif name == "schedule_impact_days":
                if abs(value) not in numbers_in(quote):
                    issues.append("value not in its evidence")

                if wrong_sign(value, quote):
                    issues.append("sign does not match evidence")

            elif name == "amount":
                issues.extend(check_amount(value, amounts, text))

                if abs(value) not in numbers_in(quote):
                    issues.append("value not in its evidence")

                if wrong_sign(value, quote):
                    issues.append("sign does not match evidence")

            elif name == "approval_status" and value == "approved":
                if not APPROVED.search(quote):
                    issues.append("no clear proof of approval")

        # Remove duplicate reasons while preserving order.
        issues = list(dict.fromkeys(issues))

        if value is not None and issues:
            field["confidence"] = min(confidence, FLAGGED_CONFIDENCE)

        elif confidence < CONFIDENCE_THRESHOLD:
            issues.append("low confidence")

        if issues:
            reasons[name] = issues

            logger.warning(
                "Validation issue | Field: %s | Issues: %s",
                name,
                ", ".join(issues),
            )

    if result.get("needs_review") and not reasons:
        reasons["document"] = ["flagged by model"]

    result["needs_review"] = bool(reasons)
    result["review_reasons"] = reasons

    if result["needs_review"]:
        logger.warning(
            "Validation completed: human review required (%d fields flagged)",
            len(reasons),
        )
    else:
        logger.info("Validation completed: no review required")

    return result, reasons
