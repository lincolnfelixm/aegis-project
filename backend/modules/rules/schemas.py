"""Pydantic schemas for Detection Rule Generator API."""

from datetime import datetime
from typing import Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class RuleGenerateRequest(BaseModel):
    description: str = Field(..., description="Threat description or ATT&CK technique to generate rule for")
    formats: List[str] = Field(
        default=["sigma"],
        description="Output formats: sigma, yara_l, kql, spl, eql",
    )
    severity: Optional[str] = Field(None, description="Override severity: informational, low, medium, high, critical")
    mitre_techniques: List[str] = Field(default_factory=list, description="MITRE ATT&CK technique IDs")


class RuleResponse(BaseModel):
    id: UUID
    title: str
    description: Optional[str]
    sigma_yaml: Optional[str]
    conversions: Optional[Dict[str, str]]
    mitre_techniques: Optional[List[str]]
    severity: Optional[str]
    tags: Optional[List[str]]
    version: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
