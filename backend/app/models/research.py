from enum import Enum
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List, Dict, Any

class ResearchStatus(str, Enum):
    """Defines the lifecycle status of a research session for the API."""
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    COMPLETED_WITH_ISSUES = "completed_with_issues"

# --- API Request Models ---

class ResearchRequest(BaseModel):
    """Request model for starting a new research session."""
    query: str = Field(..., description="The main research question or topic.", min_length=10)
    options: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Optional parameters for the research, e.g., {'template': 'academic'}.")

# --- API Response Models ---

class ResearchResponse(BaseModel):
    """Response model after successfully starting a session."""
    session_id: str
    status: str
    message: str

class SessionStatusResponse(BaseModel):
    """Detailed status response for a single research session."""
    session_id: str
    status: str
    progress: int = Field(..., ge=0, le=100)
    current_step: str
    query: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    has_report: bool

class SessionSummary(BaseModel):
    """A brief summary of a research session for list views."""
    id: str
    query: str
    status: str
    progress: int
    created_at: datetime

class SessionListResponse(BaseModel):
    """Response model for listing all research sessions."""
    sessions: List[SessionSummary]

class MessageResponse(BaseModel):
    """A generic message response for actions like pause, resume, cancel."""
    message: str