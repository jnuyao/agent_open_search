import enum
from sqlalchemy import Column, String, DateTime, JSON
from sqlalchemy.sql import func
from .database import Base

class ResearchStatus(enum.Enum):
    STARTING = "starting"
    ACTIVE = "active"
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"

class Research(Base):
    __tablename__ = "researches"

    session_id = Column(String, primary_key=True, index=True)
    query = Column(String, nullable=False)
    status = Column(String, nullable=False, default=ResearchStatus.STARTING.value)
    report = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Optional fields for more structured data, can be extended
    title = Column(String, nullable=True)
    citations = Column(JSON, nullable=True)
    report_metadata = Column(JSON, nullable=True)