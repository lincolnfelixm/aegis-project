"""SQLAlchemy models for IoC Enrichment."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID

from core.database import Base


class IoCLookup(Base):
    __tablename__ = "ioc_lookups"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    indicator_type = Column(String(20), nullable=False)   # ip, hash_md5, hash_sha1, hash_sha256, domain, url, email
    indicator_value = Column(Text, nullable=False, index=True)
    enrichment_data = Column(JSON)
    confidence_score = Column(Float)
    cached_until = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
