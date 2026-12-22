
import json
from pathlib import Path

from extractor.validation import validate_extraction


TEXT = (
    "Prior $1,000.00 Change $200.00 "
    "Revised $1,200.00 Quote $150.00"
)


def extraction(amount):
    empty_field = {
        "value": None,
        "confidence": 0.0,
        "quote": None,
        "page": None,
    }

    field_names = [
        "project_name",
        "contract_number",
        "change_order_number",
        "date",
        "requested_by",
        "description",
        "schedule_impact_days",
        "approval_status",
    ]

    data = {
        name: dict(empty_field)
        for name in field_names
    }

    data["amount"] = {
        "value": amount,
        "confidence": 0.95,
        "quote": "Change $200.00",
        "page": 1,
    }

    # Match the actual AmountEvidence schema.
    # Only "change" and "supporting" are valid roles.
    data["amounts"] = [
        {
            "value": 200,
            "role": "change",
        },
        {
            "value": 150,
            "role": "supporting",
        },
    ]

    data["needs_review"] = False

    return data


def save_result(test_name, result):
    output_dir = Path("outputs/test_results")
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "{}.json".format(test_name)

    output_file.write_text(
        json.dumps(result, indent=2, ensure_ascii=False, default=str),
        encoding="utf-8",
    )


def run_validation(data, pages):
    return validate_extraction(data, pages)


def reasons_text(reasons):
    return str(reasons).lower()


def test_correct_amount_passes():
    validated, reasons = run_validation(extraction(200), [TEXT])

    save_result(
        "test_correct_amount_passes",
        {
            "validated_extraction": validated,
            "validation_reasons": reasons,
            "passed": True,
        },
    )

    assert "amount" not in reasons_text(reasons)


def test_wrong_amount_is_flagged():
    data = extraction(150)

    # The extracted amount conflicts with the source quote.
    validated, reasons = run_validation(data, [TEXT])

    save_result(
        "test_wrong_amount_is_flagged",
        {
            "validated_extraction": validated,
            "validation_reasons": reasons,
            "passed": bool(reasons),
        },
    )

    assert reasons
    assert validated["needs_review"] is True


def test_invented_amount_is_flagged():
    data = extraction(999)

    data["amount"]["quote"] = "Change $999.00"

    validated, reasons = run_validation(data, [TEXT])

    save_result(
        "test_invented_amount_is_flagged",
        {
            "validated_extraction": validated,
            "validation_reasons": reasons,
            "passed": bool(reasons),
        },
    )

    assert reasons
    assert validated["needs_review"] is True


def test_wrong_evidence_page_is_flagged():
    data = extraction(200)

    data["amount"]["page"] = 2

    validated, reasons = run_validation(
        data,
        [TEXT, "This is page two."],
    )

    save_result(
        "test_wrong_evidence_page_is_flagged",
        {
            "validated_extraction": validated,
            "validation_reasons": reasons,
            "passed": bool(reasons),
        },
    )

    assert reasons
    assert validated["needs_review"] is True


def test_deduction_must_be_negative():
    data = extraction(500)

    data["amount"] = {
        "value": 500,
        "confidence": 0.95,
        "quote": "Deduction ($500.00)",
        "page": 1,
    }

    validated, reasons = run_validation(
        data,
        ["Deduction ($500.00)"],
    )

    save_result(
        "test_deduction_must_be_negative",
        {
            "validated_extraction": validated,
            "validation_reasons": reasons,
            "passed": bool(reasons),
        },
    )

    assert reasons
    assert validated["needs_review"] is True
