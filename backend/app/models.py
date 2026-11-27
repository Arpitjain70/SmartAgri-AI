"""SQLAlchemy ORM models for assessment audit logging and persistence."""
from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Float, Integer, JSON, String
from app.database import Base


class AssessmentRecord(Base):
    __tablename__ = "assessments"

    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    country = Column(String(80), nullable=True)
    state = Column(String(80), nullable=True)
    district = Column(String(80), nullable=True)
    village_or_city = Column(String(120), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    selected_crop = Column(String(64), nullable=True)
    recommended_crop = Column(String(64), nullable=True)
    irrigation_urgency = Column(Float, nullable=True)
    net_irrigation_mm_day = Column(Float, nullable=True)
    request_payload = Column(JSON, nullable=False)
    response_payload = Column(JSON, nullable=False)
