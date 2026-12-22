import re
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Evidence(Strict):
    confidence: float = Field(ge=0, le=1)
    quote: Optional[str]
    page: Optional[int]


class TextField(Evidence):
    value: Optional[str]


class AmountField(Evidence):
    value: Optional[float]


class DaysField(Evidence):
    value: Optional[int]


class StatusField(Evidence):
    value: Optional[Literal["approved", "pending", "rejected"]]


class Amount(Strict):
    value: float
    role: Literal["change", "supporting"]


class ChangeOrderExtraction(Strict):
    project_name: TextField
    contract_number: TextField
    change_order_number: TextField
    date: TextField
    requested_by: TextField
    description: TextField
    amount: AmountField
    schedule_impact_days: DaysField
    approval_status: StatusField
    amounts: list[Amount]
    needs_review: bool


# ---- Published output: only the fields in the brief ----
class Score(Strict):
    confidence: float = Field(ge=0, le=1)


class TextOut(Score):
    value: Optional[str]


class DateOut(Score):
    value: Optional[str] = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")


class AmountOut(Score):
    value: Optional[float]


class DaysOut(Score):
    value: Optional[int]


class StatusOut(Score):
    value: Optional[Literal["approved", "pending", "rejected"]]


class ChangeOrderOutput(Strict):
    project_name: TextOut
    contract_number: TextOut
    change_order_number: TextOut
    date: DateOut
    requested_by: TextOut
    description: TextOut
    amount: AmountOut
    schedule_impact_days: DaysOut
    approval_status: StatusOut
    needs_review: bool


def to_output(result: dict) -> dict:
    output = {}
    for name in ChangeOrderOutput.model_fields:
        if name == "needs_review":
            continue
        field = result.get(name, {"value": None, "confidence": 0.0})
        output[name] = {"value": field["value"], "confidence": field["confidence"]}
    if output["date"]["value"] and not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}", output["date"]["value"]
    ):
        output["date"] = {"value": None, "confidence": 0.0}
    output["needs_review"] = result["needs_review"]
    return ChangeOrderOutput.model_validate(output).model_dump()
