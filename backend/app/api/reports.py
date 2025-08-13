from fastapi import APIRouter, HTTPException, status, Depends
from typing import List
from datetime import datetime
from sqlalchemy.orm import Session

from ..models.reports import Report, ReportSummary, ReportListResponse
from ..database import crud, database

router = APIRouter()

@router.get("/", 
            response_model=ReportListResponse,
            summary="List all available research reports")
async def list_reports(db: Session = Depends(database.get_db)):
    """
    Retrieves a summary of all generated research reports from the database.
    """
    all_researches = crud.get_all_researches(db)
    # Filter for researches that have a report and are marked as completed
    completed_reports = [r for r in all_researches if r.report and r.status == 'completed']

    summaries = [
        ReportSummary(
            id=report.session_id,
            title=report.title or "Untitled Report", # Provide a fallback for the title
            session_id=report.session_id,
            created_at=report.updated_at or report.created_at, # Provide a fallback for updated_at
            quality_level=report.report_metadata.get("quality_level", "N/A") if report.report_metadata else "N/A"
        )
        for report in completed_reports
    ]
    return ReportListResponse(reports=summaries)

@router.get("/{session_id}", 
            response_model=Report,
            summary="Get a specific research report")
async def get_report(session_id: str, db: Session = Depends(database.get_db)):
    """
    Retrieves the full details of a single research report by its session ID.
    """
    from ..models.reports import ReportMetadata # Local import to avoid circular dependency issues
    research = crud.get_research(db, session_id)

    if not research or not research.report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found for this session.")
    
    # Safely handle potentially missing data from the database to prevent validation errors
    metadata_payload = research.report_metadata or {}
    citations_payload = research.citations or {}

    # Adapt the database model to the Pydantic response model
    return Report(
        id=research.session_id,
        title=research.title or "Untitled Report",
        content=research.report or "No content available.",
        session_id=research.session_id,
        user_id="demo_user",
        format="html",
        citations=citations_payload.get("citations", []),
        metadata=ReportMetadata(**metadata_payload),
        created_at=research.created_at,
        updated_at=research.updated_at or research.created_at # Provide a fallback for updated_at
    )

@router.delete("/{session_id}", 
               status_code=status.HTTP_204_NO_CONTENT,
               summary="Delete a research report")
async def delete_report(session_id: str, db: Session = Depends(database.get_db)):
    """
    Deletes a research report's content from a session, but preserves the session record.
    """
    research = crud.get_research(db, session_id)
    if not research or not research.report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    
    # Nullify the report-related fields instead of deleting the record
    research.title = None
    research.report = None
    research.citations = None
    research.report_metadata = None
    db.commit()
    return