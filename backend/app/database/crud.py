import logging
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional, List
from . import models

logger = logging.getLogger(__name__)

def get_research(db: Session, session_id: str) -> Optional[models.Research]:
    """Retrieve a research session by its session ID."""
    logger.info(f"Fetching research record for session_id: {session_id}")
    return db.query(models.Research).filter(models.Research.session_id == session_id).first()

def get_all_researches(db: Session, skip: int = 0, limit: int = 100) -> List[models.Research]:
    """Retrieve all research sessions with pagination."""
    logger.info(f"Fetching all research records with skip={skip}, limit={limit}")
    return db.query(models.Research).offset(skip).limit(limit).all()

def get_researches_by_status(db: Session, status: models.ResearchStatus, skip: int = 0, limit: int = 100) -> List[models.Research]:
    """Retrieve all research sessions with a specific status."""
    logger.info(f"Fetching research records with status '{status.value}'")
    return db.query(models.Research).filter(models.Research.status == status.value).offset(skip).limit(limit).all()

def create_research(db: Session, session_id: str, query: str, options: Dict[str, Any]) -> models.Research:
    """Create a new research session record."""
    logger.info(f"Creating new research record for session_id: {session_id}")
    db_research = models.Research(
        session_id=session_id,
        query=query,
        status=models.ResearchStatus.STARTING.value,
        report=""  # Initially empty
    )
    db.add(db_research)
    db.commit()
    db.refresh(db_research)
    logger.info(f"Successfully created research record for session_id: {session_id}")
    return db_research

def update_research_status(db: Session, session_id: str, status: models.ResearchStatus) -> Optional[models.Research]:
    """Update the status of a research session."""
    logger.info(f"Updating status for session_id {session_id} to '{status.value}'")
    db_research = get_research(db, session_id)
    if db_research:
        db_research.status = status.value
        db.commit()
        db.refresh(db_research)
        logger.info(f"Successfully updated status for session_id: {session_id}")
    else:
        logger.warning(f"Attempted to update status for non-existent session_id: {session_id}")
    return db_research

def update_research_report(db: Session, session_id: str, report: str, title: str) -> Optional[models.Research]:
    """Update the final report and title of a research session."""
    logger.info(f"Saving final report for session_id: {session_id}")
    db_research = get_research(db, session_id)
    if db_research:
        db_research.report = report
        db_research.title = title
        # The ResearchManager is now responsible for setting the final status,
        # so we no longer set it here.
        db.commit()
        db.refresh(db_research)
        logger.info(f"Successfully saved report and title for session_id: {session_id}")
    else:
        logger.warning(f"Attempted to save report for non-existent session_id: {session_id}")
    return db_research
