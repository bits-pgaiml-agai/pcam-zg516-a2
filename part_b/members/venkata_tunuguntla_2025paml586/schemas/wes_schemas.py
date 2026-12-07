from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class ExceptionType(str, Enum):
    short_pick = "short_pick"
    stuck_cubby = "stuck_cubby"
    asn_damage = "asn_damage"
    wave_hold = "wave_hold"
    pack_weight_fail = "pack_weight_fail"
    ship_chute_jam = "ship_chute_jam"
    inventory_variance = "inventory_variance"
    unscannable_barcode = "unscannable_barcode"
    other = "other"


class Severity(str, Enum):
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"
    P4 = "P4"


class Zone(str, Enum):
    put_wall = "put_wall"
    pick = "pick"
    receiving = "receiving"
    packing = "packing"
    shipping = "shipping"
    inventory = "inventory"
    system = "system"


class ClassifierInput(BaseModel):
    ticket_id: str = Field(min_length=3, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")
    free_text: str = Field(min_length=20, max_length=4000)
    station_id: str | None = Field(default=None, max_length=40)
    observed_sku: str | None = Field(default=None, max_length=40)
    order_id: str | None = Field(default=None, max_length=40)


class ClassifierOutput(BaseModel):
    exception_type: ExceptionType
    zone: Zone
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str = Field(min_length=20, max_length=500)
    secondary_labels: list[str] = Field(default_factory=list, max_length=5)


class SeverityInput(BaseModel):
    ticket_id: str = Field(min_length=3, max_length=40)
    exception_type: ExceptionType
    zone: Zone
    orders_blocked: int = Field(ge=0, le=100000)
    sla_minutes_remaining: int | None = Field(default=None, ge=-1000, le=10080)
    is_customer_facing: bool = False
    free_text: str = Field(min_length=10, max_length=4000)


class SeverityOutput(BaseModel):
    severity: Severity
    escalation_team: str | None = None
    sla_action: Literal["freeze_wave", "page_oncall", "queue_research", "monitor"] 
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str = Field(min_length=20, max_length=500)

    @model_validator(mode="after")
    def p1_requires_escalation(self):
        if self.severity == Severity.P1 and not self.escalation_team:
            raise ValueError("P1 warehouse exceptions must name an escalation_team")
        if self.severity in {Severity.P3, Severity.P4} and self.sla_action == "page_oncall":
            raise ValueError("P3/P4 must not page on-call")
        return self


class RemediationInput(BaseModel):
    ticket_id: str
    exception_type: ExceptionType
    severity: Severity
    zone: Zone
    constraints: list[str] = Field(default_factory=list, max_length=12)
    free_text: str = Field(min_length=10, max_length=4000)


class RemediationStep(BaseModel):
    step_no: int = Field(ge=1, le=20)
    action: str = Field(min_length=5, max_length=240)
    owner_role: Literal["operator", "lead", "supervisor", "wes_admin", "inventory"]


class RemediationOutput(BaseModel):
    exception_type: ExceptionType
    steps: list[RemediationStep] = Field(min_length=1, max_length=10)
    recount_required: bool = False
    hold_inventory: bool = False
    tool_hints: list[str] = Field(default_factory=list, max_length=8)
    rationale: str = Field(min_length=20, max_length=500)

    @model_validator(mode="after")
    def short_pick_requires_recount(self):
        if self.exception_type == ExceptionType.short_pick and not self.recount_required:
            raise ValueError("short_pick remediation must set recount_required=true")
        return self


class HandoffInput(BaseModel):
    shift: Literal["A", "B", "C"]
    open_tickets: list[str] = Field(min_length=1, max_length=30)
    classifier_summaries: list[str] = Field(min_length=1, max_length=30)
    severity_summaries: list[str] = Field(min_length=1, max_length=30)
    remediation_summaries: list[str] = Field(min_length=1, max_length=30)


class HandoffOutput(BaseModel):
    executive_summary: str = Field(min_length=40, max_length=800)
    top_risks: list[str] = Field(min_length=1, max_length=5)
    follow_ups: list[str] = Field(min_length=1, max_length=8)
    blocked_orders_estimate: int = Field(ge=0, le=100000)
