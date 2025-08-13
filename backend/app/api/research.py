import logging
from fastapi import APIRouter, HTTPException, status, Depends, BackgroundTasks
from typing import List
from sqlalchemy.orm import Session

from ..services.research_manager import research_manager
from ..models.research import (
    ResearchRequest,
    ResearchResponse,
    SessionStatusResponse,
    SessionListResponse,
    SessionSummary,
    MessageResponse,
)
from ..database import crud, database, models

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post("/start", 
             response_model=ResearchResponse, 
             status_code=status.HTTP_202_ACCEPTED,
             summary="Start a new research session")
async def start_research(request: ResearchRequest, background_tasks: BackgroundTasks):
    """
    Initiates a new research task using the centralized ResearchManager and BackgroundTasks.
    This is the definitive, reliable way to start a research session.
    """
    logger.info(f"Received REST API research request for query: '{request.query}'")
    
    session_id = await research_manager.start_research_session(
        background_tasks=background_tasks,
        query=request.query,
        options=request.options or {}
    )
    
    logger.info(f"Research session task for ID {session_id} has been added to the background.")
    
    return ResearchResponse(
        session_id=session_id,
        status="starting", # The session starts in this state, the background task will update it
        message="Research session has been successfully started."
    )

@router.get("/{session_id}/status", 
            response_model=SessionStatusResponse, 
            summary="Get research session status")
async def get_research_status(session_id: str, db: Session = Depends(database.get_db)):
    """
    Retrieves the current status of a specific research session from the database.
    Real-time progress is sent via WebSocket.
    """
    research = crud.get_research(db, session_id)
    
    if not research:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research session not found.")
    
    return SessionStatusResponse(
        session_id=research.session_id,
        status=research.status,
        progress=100 if research.status in ["completed", "failed", "completed_with_issues"] else 0,
        current_step=f"Session status: {research.status}",
        query=research.query,
        created_at=research.created_at.isoformat(),
        updated_at=research.updated_at.isoformat() if research.updated_at else None,
        completed_at=research.updated_at.isoformat() if research.status in ["completed", "failed", "completed_with_issues"] else None,
        has_report=bool(research.report)
    )

# @router.put("/{session_id}/pause", 
#             response_model=MessageResponse, 
#             summary="Pause a research session")
# async def pause_research(session_id: str, db: Session = Depends(database.get_db)):
#     """Pauses an active research session."""
#     # This functionality needs to be reimplemented in the ResearchManager
#     raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Pausing is not yet supported in v2.")

# @router.put("/{session_id}/resume", 
#             response_model=MessageResponse, 
#             summary="Resume a research session")
# async def resume_research(session_id: str, db: Session = Depends(database.get_db)):
#     """Resumes a paused research session."""
#     # This functionality needs to be reimplemented in the ResearchManager
#     raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Resuming is not yet supported in v2.")

# @router.delete("/{session_id}", 
#                response_model=MessageResponse, 
#                summary="Cancel a research session")
# async def cancel_research(session_id: str, db: Session = Depends(database.get_db)):
#     """Cancels an ongoing research session."""
#     # This functionality needs to be reimplemented in the ResearchManager
#     raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Cancelling is not yet supported in v2.")

@router.get("/stuck", 
            response_model=SessionListResponse, 
            summary="List all stuck research sessions")
async def list_stuck_sessions(db: Session = Depends(database.get_db)):
    """Retrieves a list of all research sessions currently in the 'starting' state."""
    sessions_data = crud.get_researches_by_status(db, status=models.ResearchStatus.STARTING)
    
    adapted_sessions = [
        SessionSummary(
            id=s.session_id,
            query=s.query,
            status=s.status,
            progress=0,
            created_at=s.created_at.isoformat()
        )
        for s in sessions_data if s
    ]
    
    return SessionListResponse(sessions=adapted_sessions)

@router.get("/", 
            response_model=SessionListResponse, 
            summary="List all research sessions")
async def list_research_sessions(db: Session = Depends(database.get_db)):
    """Retrieves a list of all current and past research sessions from the database."""
    sessions_data = crud.get_all_researches(db, skip=0, limit=100)
    
    adapted_sessions = [
        SessionSummary(
            id=s.session_id,
            query=s.query,
            status=s.status,
            progress=100 if s.status in ["completed", "failed", "completed_with_issues"] else 0,
            created_at=s.created_at.isoformat()
        )
        for s in sessions_data if s
    ]
    
    return SessionListResponse(sessions=adapted_sessions)