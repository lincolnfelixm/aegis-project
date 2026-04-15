"""SQLAlchemy models for Alert Triage."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from core.database import Base


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    raw_data = Column(JSON, nullable=False)
    source = Column(String(100))
    title = Column(String(500))
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    triage_results = relationship("TriageResult", back_populates="alert", cascade="all, delete-orphan")


class TriageResult(Base):
    __tablename__ = "triage_results"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    alert_id = Column(UUID(as_uuid=True), ForeignKey("alerts.id"), nullable=False)
    ai_provider = Column(String(20))   # 'ollama' | 'anthropic'
    model_used = Column(String(100))
    result = Column(JSON, nullable=False)
    analyst_feedback = Column(String(20))  # 'agree' | 'disagree' | null
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    alert = relationship("Alert", back_populates="triage_results")
