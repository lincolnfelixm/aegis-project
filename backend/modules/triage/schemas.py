"""Pydantic schemas for Alert Triage API."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


# --- Request schemas ---

class AlertCreate(BaseModel):
    raw_data: Dict[str, Any] = Field(..., description="Raw alert JSON from SIEM or other source")
    source: Optional[str] = Field(None, description="Alert source (e.g., 'splunk', 'sentinel', 'crowdstrike')")
    title: Optional[str] = Field(None, description="Short alert title")


class TriageFeedback(BaseModel):
    feedback: str = Field(..., pattern="^(agree|disagree)$", description="Analyst feedback on triage result")


# --- Response schemas ---

class MITREMapping(BaseModel):
    technique: str = Field(..., description="MITRE ATT&CK technique ID (e.g., T1059.001)")
    name: str = Field("", description="Technique name")
    confidence: float = Field(..., ge=0.0, le=1.0)


class FiveW2H(BaseModel):
    what: str = ""
    when: str = ""
    where: str = ""
    who: str = ""
    why: str = ""
    how: str = ""
    how_much: str = ""


class ActionPlan(BaseModel):
    n1: str = Field("", description="Tier 1 (SOC Analyst) actions")
    n2: str = Field("", description="Tier 2 (Incident Responder) actions")
    n3: str = Field("", description="Tier 3 (Threat Hunter / Engineering) actions")


class TriageOutput(BaseModel):
    analise_tecnica: str = Field(..., description="Technical analysis summary")
    five_w2h: FiveW2H
    iocs: List[str] = Field(default_factory=list, description="Extracted IoCs")
    mitre_mapping: List[MITREMapping] = Field(default_factory=list)
    risk_score: int = Field(..., ge=0, le=100)
    severity: str = Field(..., pattern="^P[1-4]$")
    decisao: str = Field(..., description="Verdict: Verdadeiro Positivo | Falso Positivo | Requer Investigação")
    plano_acao: ActionPlan


class TriageResultResponse(BaseModel):
    id: UUID
    alert_id: UUID
    ai_provider: str
    model_used: str
    result: TriageOutput
    analyst_feedback: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AlertResponse(BaseModel):
    id: UUID
    raw_data: Dict[str, Any]
    source: Optional[str]
    title: Optional[str]
    created_at: datetime
    triage_results: List[TriageResultResponse] = []

    model_config = {"from_attributes": True}
