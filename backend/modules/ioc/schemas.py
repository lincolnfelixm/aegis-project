"""Pydantic schemas for IoC Enrichment API."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class IoCRequest(BaseModel):
    value: str = Field(..., description="The indicator value (IP, hash, domain, URL, email)")
    type: Optional[str] = Field(None, description="Indicator type override — auto-detected if omitted")


class IoCBulkRequest(BaseModel):
    indicators: List[IoCRequest] = Field(..., min_length=1, max_length=100)


class SourceResult(BaseModel):
    source: str = Field(..., description="Source name (e.g., 'virustotal', 'abuseipdb')")
    found: bool = False
    malicious: bool = False
    score: Optional[float] = Field(None, ge=0.0, le=100.0)
    raw_data: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None


class IoCResponse(BaseModel):
    id: UUID
    indicator_type: str
    indicator_value: str
    confidence_score: Optional[float]
    sources: List[SourceResult] = []
    enrichment_data: Optional[Dict[str, Any]] = None
    created_at: datetime

    model_config = {"from_attributes": True}
