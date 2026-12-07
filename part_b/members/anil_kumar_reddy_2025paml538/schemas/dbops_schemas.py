from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class IncidentType(str, Enum):
    connectivity = "connectivity"
    performance = "performance"
    locking = "locking"
    replication_lag = "replication_lag"
    storage_capacity = "storage_capacity"
    backup_failure = "backup_failure"
    data_corruption = "data_corruption"
    auth_failure = "auth_failure"
    config_drift = "config_drift"
    other = "other"


class Severity(str, Enum):
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"
    P4 = "P4"


class Engine(str, Enum):
    postgres = "postgres"
    mysql = "mysql"
    sqlserver = "sqlserver"
    oracle = "oracle"
    unknown = "unknown"


class TriageInput(BaseModel):
    incident_id: str = Field(min_length=3, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")
    alert_text: str = Field(min_length=20, max_length=4000)
    service_name: str = Field(min_length=2, max_length=80)
    engine: Engine = Engine.unknown
    environment: Literal["prod", "stage", "dev"] = "prod"


class TriageOutput(BaseModel):
    incident_type: IncidentType
    engine: Engine
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str = Field(min_length=20, max_length=500)
    suspected_components: list[str] = Field(default_factory=list, max_length=6)


class ImpactInput(BaseModel):
    incident_id: str
    incident_type: IncidentType
    environment: Literal["prod", "stage", "dev"]
    affected_sessions: int = Field(ge=0, le=1000000)
    error_rate_pct: float = Field(ge=0.0, le=100.0)
    customer_impact: bool = False
    alert_text: str = Field(min_length=10, max_length=4000)


class ImpactOutput(BaseModel):
    severity: Severity
    escalation_team: str | None = None
    page_oncall: bool = False
    change_freeze_recommended: bool = False
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str = Field(min_length=20, max_length=500)

    @model_validator(mode="after")
    def p1_requires_escalation(self):
        if self.severity == Severity.P1 and not self.escalation_team:
            raise ValueError("P1 database incidents must name an escalation_team")
        if self.severity == Severity.P1 and not self.page_oncall:
            raise ValueError("P1 database incidents must set page_oncall=true")
        return self


class RemediationInput(BaseModel):
    incident_id: str
    incident_type: IncidentType
    severity: Severity
    engine: Engine
    constraints: list[str] = Field(default_factory=list, max_length=12)
    alert_text: str = Field(min_length=10, max_length=4000)


class RemediationStep(BaseModel):
    step_no: int = Field(ge=1, le=20)
    action: str = Field(min_length=5, max_length=240)
    owner_role: Literal["dba", "sre", "app_owner", "platform", "security"]
    risk: Literal["low", "medium", "high"]


class RemediationOutput(BaseModel):
    incident_type: IncidentType
    steps: list[RemediationStep] = Field(min_length=1, max_length=10)
    backup_check_required: bool = False
    rollback_plan: str = Field(min_length=20, max_length=500)
    rationale: str = Field(min_length=20, max_length=500)

    @model_validator(mode="after")
    def corruption_requires_backup_check(self):
        if self.incident_type == IncidentType.data_corruption and not self.backup_check_required:
            raise ValueError("data_corruption remediation must set backup_check_required=true")
        return self


class RcaInput(BaseModel):
    incident_id: str
    triage_summary: str = Field(min_length=20, max_length=2000)
    impact_summary: str = Field(min_length=20, max_length=2000)
    remediation_summary: str = Field(min_length=20, max_length=2000)
    timeline: list[str] = Field(min_length=1, max_length=20)


class RcaOutput(BaseModel):
    root_cause_hypothesis: str = Field(min_length=30, max_length=600)
    contributing_factors: list[str] = Field(min_length=1, max_length=6)
    preventive_actions: list[str] = Field(min_length=1, max_length=8)
    detection_gaps: list[str] = Field(min_length=1, max_length=5)
    confidence: float = Field(ge=0.0, le=1.0)
