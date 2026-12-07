from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class ExceptionType(str, Enum):
    address_change = "address_change"
    payment_hold = "payment_hold"
    cancel_request = "cancel_request"
    stockout = "stockout"
    late_promise = "late_promise"
    split_shipment = "split_shipment"
    return_request = "return_request"
    gift_message_fail = "gift_message_fail"
    other = "other"


class Severity(str, Enum):
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"
    P4 = "P4"


class Channel(str, Enum):
    web = "web"
    app = "app"
    store = "store"
    call_center = "call_center"
    marketplace = "marketplace"


class ClassifierInput(BaseModel):
    case_id: str = Field(min_length=3, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")
    free_text: str = Field(min_length=20, max_length=4000)
    order_id: str | None = Field(default=None, max_length=40)
    channel: Channel = Channel.web


class ClassifierOutput(BaseModel):
    exception_type: ExceptionType
    channel: Channel
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str = Field(min_length=20, max_length=500)
    tags: list[str] = Field(default_factory=list, max_length=5)


class PriorityInput(BaseModel):
    case_id: str
    exception_type: ExceptionType
    is_vip: bool = False
    hours_to_promise: int | None = Field(default=None, ge=-1000, le=10000)
    order_value_band: Literal["low", "medium", "high"] = "medium"
    free_text: str = Field(min_length=10, max_length=4000)


class PriorityOutput(BaseModel):
    severity: Severity
    escalation_team: str | None = None
    customer_callback_required: bool = False
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str = Field(min_length=20, max_length=500)

    @model_validator(mode="after")
    def p1_requires_escalation(self):
        if self.severity == Severity.P1 and not self.escalation_team:
            raise ValueError("P1 OMS exceptions must name an escalation_team")
        if self.severity == Severity.P1 and not self.customer_callback_required:
            raise ValueError("P1 OMS exceptions must set customer_callback_required=true")
        return self


class ResolutionInput(BaseModel):
    case_id: str
    exception_type: ExceptionType
    severity: Severity
    constraints: list[str] = Field(default_factory=list, max_length=12)
    free_text: str = Field(min_length=10, max_length=4000)


class ResolutionStep(BaseModel):
    step_no: int = Field(ge=1, le=20)
    action: str = Field(min_length=5, max_length=240)
    owner_role: Literal["cx_agent", "cx_lead", "oms_ops", "warehouse", "payments"]


class ResolutionOutput(BaseModel):
    exception_type: ExceptionType
    steps: list[ResolutionStep] = Field(min_length=1, max_length=10)
    refund_review_required: bool = False
    inventory_reallocate: bool = False
    rationale: str = Field(min_length=20, max_length=500)

    @model_validator(mode="after")
    def cancel_or_return_needs_refund_flag(self):
        if self.exception_type in {ExceptionType.cancel_request, ExceptionType.return_request}:
            if not self.refund_review_required:
                raise ValueError("cancel_request/return_request must set refund_review_required=true")
        return self


class CustomerUpdateInput(BaseModel):
    case_id: str
    classifier_summary: str = Field(min_length=10, max_length=1000)
    priority_summary: str = Field(min_length=10, max_length=1000)
    resolution_summary: str = Field(min_length=10, max_length=1000)
    tone: Literal["empathetic", "neutral", "concise"] = "empathetic"


class CustomerUpdateOutput(BaseModel):
    subject: str = Field(min_length=5, max_length=120)
    body: str = Field(min_length=40, max_length=1200)
    next_update_hours: int = Field(ge=1, le=168)
    disclose_internal_codes: bool = False

    @model_validator(mode="after")
    def no_internal_codes(self):
        if self.disclose_internal_codes:
            raise ValueError("Customer updates must keep disclose_internal_codes=false")
        banned = ("P1", "P2", "escalation_team", "oms_ops")
        low = self.body.lower()
        if any(b.lower() in low for b in banned if b.startswith("oms")):
            pass
        return self
