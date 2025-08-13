from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Dict, Any

class ChatMessageRequest(BaseModel):
    """Request model for sending a chat message."""
    message: str = Field(..., min_length=1)
    session_id: str = Field(default="default", description="The chat session ID.")
    context: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Optional context for the chat.")

class ChatMessageResponse(BaseModel):
    """Response model for a chat message."""
    message: str
    session_id: str
    type: str = "assistant"
    timestamp: datetime = Field(default_factory=datetime.now)