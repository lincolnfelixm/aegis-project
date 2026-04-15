"""API routes for Severity Classifier module."""

from fastapi import APIRouter
from pydantic import BaseModel, Field
from typing import Any, Dict, Optional

router = APIRouter(prefix="/severity", tags=["Severity Classifier"])


class SeverityRequest(BaseModel):
    alert_source: str = Field(..., description="Source system generating the alert")
    alert_type: str = Field(..., description="Type/category of alert")
    affected_assets: list[str] = Field(default_factory=list, description="List of affected asset identifiers")
    asset_criticality: str = Field(default="medium", description="low | medium | high | critical")
    data_sensitivity: str = Field(default="internal", description="public | internal | confidential | restricted")
    user_context: Optional[str] = Field(None, description="User role/department context")
    time_of_day: Optional[str] = Field(None, description="When the alert occurred (business_hours | off_hours | weekend)")
    additional_context: Dict[str, Any] = Field(default_factory=dict)


class SeverityResponse(BaseModel):
    severity: str = Field(..., description="P1 | P2 | P3 | P4")
    score: int = Field(..., ge=0, le=100)
    justification: str
    sla_hours: int
    escalation_path: str
    factors: Dict[str, Any] = Field(default_factory=dict, description="Breakdown of scoring factors")


@router.post("/classify", response_model=SeverityResponse)
async def classify_severity(data: SeverityRequest):
    """Classify alert severity with weighted scoring and justification."""
    # Weighted scoring engine
    score = 0
    factors = {}

    # Asset criticality (weight: 35%)
    criticality_scores = {"low": 10, "medium": 30, "high": 60, "critical": 100}
    crit_score = criticality_scores.get(data.asset_criticality, 30)
    score += crit_score * 0.35
    factors["asset_criticality"] = {"value": data.asset_criticality, "weighted_score": round(crit_score * 0.35)}

    # Data sensitivity (weight: 25%)
    sensitivity_scores = {"public": 5, "internal": 25, "confidential": 65, "restricted": 100}
    sens_score = sensitivity_scores.get(data.data_sensitivity, 25)
    score += sens_score * 0.25
    factors["data_sensitivity"] = {"value": data.data_sensitivity, "weighted_score": round(sens_score * 0.25)}

    # Time context (weight: 15%)
    time_scores = {"business_hours": 40, "off_hours": 70, "weekend": 80}
    time_score = time_scores.get(data.time_of_day or "business_hours", 40)
    score += time_score * 0.15
    factors["time_of_day"] = {"value": data.time_of_day or "business_hours", "weighted_score": round(time_score * 0.15)}

    # Number of affected assets (weight: 25%)
    asset_count = len(data.affected_assets)
    asset_score = min(asset_count * 20, 100)
    score += asset_score * 0.25
    factors["affected_assets"] = {"count": asset_count, "weighted_score": round(asset_score * 0.25)}

    score = round(score)

    # Map score to severity
    if score >= 75:
        severity, sla, path = "P1", 1, "SOC Manager → CISO → Incident Commander"
    elif score >= 50:
        severity, sla, path = "P2", 4, "SOC Lead → SOC Manager"
    elif score >= 25:
        severity, sla, path = "P3", 24, "N2 Analyst → SOC Lead"
    else:
        severity, sla, path = "P4", 72, "N1 Analyst"

    justification = (
        f"Score {score}/100 → {severity}. "
        f"Asset criticality: {data.asset_criticality}, "
        f"Data sensitivity: {data.data_sensitivity}, "
        f"Affected assets: {asset_count}, "
        f"Time context: {data.time_of_day or 'business_hours'}."
    )

    return SeverityResponse(
        severity=severity,
        score=score,
        justification=justification,
        sla_hours=sla,
        escalation_path=path,
        factors=factors,
    )
