from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Dict, Any, Optional

class ReportMetadata(BaseModel):
    """Metadata associated with a research report."""
    reasoning_steps: Optional[int] = Field(default=0)
    reflection_applied: Optional[bool] = Field(default=False)
    quality_score: Optional[float] = Field(default=0.0)
    quality_level: Optional[str] = Field(default="N/A")
    checkpoint_results: Optional[Dict[str, str]] = Field(default_factory=dict)

class Report(BaseModel):
    """Detailed model for a single research report."""
    id: str
    title: str
    content: str # Can be HTML or Markdown
    format: Optional[str] = "html"
    session_id: str
    user_id: Optional[str] = "default_user"
    citations: Optional[List[Dict[str, Any]]] = Field(default_factory=list)
    metadata: ReportMetadata
    created_at: datetime
    updated_at: datetime

class ReportSummary(BaseModel):
    """Summary model for listing multiple reports."""
    id: str
    title: str
    session_id: str
    created_at: datetime
    quality_level: str

class ReportListResponse(BaseModel):
    """Response model for a list of report summaries."""
    reports: List[ReportSummary]