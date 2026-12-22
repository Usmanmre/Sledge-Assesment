from typing import Optional, Union
from pydantic import BaseModel, Field, ConfigDict


class ExtractedField(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: Optional[Union[str, float, int]] = None
    confidence: float = Field(ge=0, le=1)


class ChangeOrderExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_name: ExtractedField
    contract_number: ExtractedField
    change_order_number: ExtractedField
    date: ExtractedField
    requested_by: ExtractedField
    description: ExtractedField
    amount: ExtractedField
    schedule_impact_days: ExtractedField
    approval_status: ExtractedField

    needs_review: bool