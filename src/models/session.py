"""Scraping session data models."""

from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, validator
from enum import Enum


class SessionStatus(str, Enum):
    """
    An enumeration for the possible statuses of a scraping session.

    Attributes:
        PENDING: The session has been created but has not started yet.
        RUNNING: The session is currently in progress.
        COMPLETED: The session finished successfully.
        FAILED: The session terminated due to an unrecoverable error.
        CANCELLED: The session was manually stopped before completion.
    """
    
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ScrapingStats(BaseModel):
    """
    A model to hold statistics for a completed or ongoing scraping session.

    Attributes:
        total_events_found: The total number of event listings discovered.
        new_events_saved: The number of new events successfully saved to the database.
        duplicates_skipped: The number of events that were skipped because they
                            already existed in the database.
        errors_encountered: The total count of errors that occurred during the session.
        categories_processed: The number of categories that were successfully processed.
        captchas_solved: The number of CAPTCHAs that were successfully solved.
        avg_processing_time_per_event: The average time in seconds spent processing each event.
        total_processing_time: The total duration of the session in seconds.
    """
    
    total_events_found: int = Field(0, ge=0, description="Total events discovered")
    new_events_saved: int = Field(0, ge=0, description="New events saved to database")
    duplicates_skipped: int = Field(0, ge=0, description="Duplicate events skipped")
    errors_encountered: int = Field(0, ge=0, description="Number of errors encountered")
    categories_processed: int = Field(0, ge=0, description="Categories successfully processed")
    captchas_solved: int = Field(0, ge=0, description="CAPTCHAs solved")
    
    # Performance metrics
    avg_processing_time_per_event: Optional[float] = Field(None, ge=0, description="Average time per event (seconds)")
    total_processing_time: Optional[float] = Field(None, ge=0, description="Total processing time (seconds)")
    
    @validator('new_events_saved')
    def validate_new_events(cls, v: int, values: Dict[str, Any]) -> int:
        """
        Ensures the count of new events does not exceed the total events found.

        Args:
            v: The number of new events saved.
            values: The other values in the model.

        Returns:
            The validated number of new events.

        Raises:
            ValueError: If new events saved is greater than total events found.
        """
        total = values.get('total_events_found', 0)
        if v > total:
            raise ValueError("New events cannot exceed total events found")
        return v
    
    @property
    def success_rate(self) -> float:
        """
        Calculates the success rate of the scraping session.

        The rate is defined as the percentage of new events saved out of the
        total events found.

        Returns:
            The success rate as a float between 0.0 and 100.0.
        """
        if self.total_events_found == 0:
            return 100.0
        return (self.new_events_saved / self.total_events_found) * 100
    
    class Config:
        validate_assignment = True


class ScrapingSessionBase(BaseModel):
    """
    A base model for a scraping session, containing essential fields.

    Attributes:
        status: The current status of the session.
        start_time: The UTC timestamp when the session was started.
        config_snapshot: A dictionary snapshot of the application configuration
                         used for this session, for reproducibility.
    """
    
    status: SessionStatus = Field(SessionStatus.PENDING, description="Session status")
    start_time: datetime = Field(default_factory=datetime.utcnow, description="Session start time")
    config_snapshot: Optional[Dict[str, Any]] = Field(None, description="Configuration used for session")
    
    
class ScrapingSessionCreate(ScrapingSessionBase):
    """
    A model for creating a new scraping session.

    This extends the base session with fields that are defined at the start
    of a scraping run.

    Attributes:
        user_agent: The user agent string used by the browser for this session.
        headless_mode: A boolean indicating if the browser ran in headless mode.
        categories_to_scrape: A list of category names that this session is tasked
                              with scraping.
    """
    
    user_agent: Optional[str] = Field(None, description="User agent used for scraping")
    headless_mode: bool = Field(True, description="Whether browser ran in headless mode")
    categories_to_scrape: Optional[List[str]] = Field(None, description="Categories to scrape")


class ScrapingSession(ScrapingSessionBase):
    """
    The complete model for a scraping session, representing a document in the database.

    This model includes all information about a session, from its configuration
    to its results and metadata.

    Attributes:
        session_id: A unique identifier for the session.
        end_time: The UTC timestamp when the session ended.
        user_agent: The user agent used for the session.
        headless_mode: Whether the browser was run in headless mode.
        categories_to_scrape: The list of categories targeted by the session.
        stats: The collected statistics for the session.
        errors: A list of dictionaries, each detailing an error that occurred.
        warnings: A list of warning messages generated during the session.
        created_at: The timestamp when the session document was created.
        updated_at: The timestamp of the last update to the session document.
    """
    
    session_id: str = Field(..., description="Unique session identifier")
    end_time: Optional[datetime] = Field(None, description="Session end time")
    
    # Configuration
    user_agent: Optional[str] = Field(None)
    headless_mode: bool = Field(True)
    categories_to_scrape: Optional[List[str]] = Field(None)
    
    # Results
    stats: ScrapingStats = Field(default_factory=ScrapingStats, description="Session statistics")
    errors: Optional[List[Dict[str, Any]]] = Field(None, description="Errors encountered during session")
    warnings: Optional[List[str]] = Field(None, description="Warnings generated during session")
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(None)
    
    @validator('end_time')
    def validate_end_time(cls, v: Optional[datetime], values: Dict[str, Any]) -> Optional[datetime]:
        """
        Ensures that the session's end time is not before its start time.

        Args:
            v: The end time to validate.
            values: The other values in the model.

        Returns:
            The validated end time.

        Raises:
            ValueError: If the end time is before the start time.
        """
        start_time = values.get('start_time')
        if v and start_time and v < start_time:
            raise ValueError("End time cannot be before start time")
        return v
    
    @property
    def duration(self) -> Optional[float]:
        """
        Calculates the total duration of the session in seconds.

        Returns:
            The duration in seconds, or None if the session has not ended.
        """
        if self.end_time and self.start_time:
            return (self.end_time - self.start_time).total_seconds()
        return None
    
    @property
    def is_completed(self) -> bool:
        """
        Checks if the session is in a terminal state.

        A session is considered completed if its status is COMPLETED, FAILED,
        or CANCELLED.

        Returns:
            True if the session is completed, False otherwise.
        """
        return self.status in [SessionStatus.COMPLETED, SessionStatus.FAILED, SessionStatus.CANCELLED]
    
    class Config:
        validate_assignment = True
        use_enum_values = True