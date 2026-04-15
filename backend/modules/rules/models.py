"""SQLAlchemy models for Detection Rules."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Integer, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID

from core.database import Base


class DetectionRule(Base):
    __tablename__ = "detection_rules"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    sigma_yaml = Column(Text)               # Canonical Sigma format
    conversions = Column(JSON)               # {"yara_l": "...", "kql": "...", "spl": "...", "eql": "..."}
    mitre_techniques = Column(JSON)          # stored as JSON array
    severity = Column(String(20))            # informational, low, medium, high, critical
    tags = Column(JSON)                      # stored as JSON array
    version = Column(Integer, default=1)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
