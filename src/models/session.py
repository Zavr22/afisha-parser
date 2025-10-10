"""Scraping session data models."""

from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, validator
from enum import Enum


class SessionStatus(str, Enum):
    """An enumeration for the possible statuses of a scraping session."""
    
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ScrapingStats(BaseModel):
    """A Pydantic model for storing statistics about a scraping session.

    Attributes:
        total_events_found: The total number of events discovered during the session.
        new_events_saved: The number of new events that were saved to the database.
        duplicates_skipped: The number of duplicate events that were found and skipped.
        errors_encountered: The total number of errors that occurred.
        categories_processed: The number of categories that were successfully processed.
        captchas_solved: The number of CAPTCHAs that were successfully solved.
        avg_processing_time_per_event: The average time in seconds to process each event.
        total_processing_time: The total time in seconds for the entire session.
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
    def validate_new_events(cls, v, values):
        """Validates that the number of new events does not exceed the total events found.

        Args:
            v: The number of new events saved.
            values: The dictionary of other model values.

        Returns:
            The validated number of new events.
        """
        total = values.get('total_events_found', 0)
        if v > total:
            raise ValueError("New events cannot exceed total events found")
        return v
    
    @property
    def success_rate(self) -> float:
        """Calculates the success rate of the scraping session.

        The success rate is the percentage of new events saved out of the total
        events found.

        Returns:
            The success rate as a float between 0.0 and 100.0.
        """
        if self.total_events_found == 0:
            return 100.0
        return (self.new_events_saved / self.total_events_found) * 100
    
    class Config:
        validate_assignment = True


class ScrapingSessionBase(BaseModel):
    """A base Pydantic model for a scraping session.

    Attributes:
        status: The current status of the session.
        start_time: The timestamp when the session started.
        config_snapshot: A dictionary snapshot of the configuration used for this session.
    """
    
    status: SessionStatus = Field(SessionStatus.PENDING, description="Session status")
    start_time: datetime = Field(default_factory=datetime.utcnow, description="Session start time")
    config_snapshot: Optional[Dict[str, Any]] = Field(None, description="Configuration used for session")
    
    
class ScrapingSessionCreate(ScrapingSessionBase):
    """A Pydantic model for creating a new scraping session.

    Inherits from `ScrapingSessionBase` and adds fields specific to session creation.

    Attributes:
        user_agent: The user agent string used for the scraping session.
        headless_mode: A flag indicating if the browser ran in headless mode.
        categories_to_scrape: A list of category names that were targeted for scraping.
    """
    
    user_agent: Optional[str] = Field(None, description="User agent used for scraping")
    headless_mode: bool = Field(True, description="Whether browser ran in headless mode")
    categories_to_scrape: Optional[List[str]] = Field(None, description="Categories to scrape")


class ScrapingSession(ScrapingSessionBase):
    """The complete Pydantic model for a scraping session, including all metadata and results.

    Inherits from `ScrapingSessionBase` and adds fields for tracking the session's
    progress, results, and metadata.

    Attributes:
        session_id: The unique identifier for the session.
        end_time: The timestamp when the session ended.
        user_agent: The user agent used.
        headless_mode: Whether the browser was in headless mode.
        categories_to_scrape: The list of targeted categories.
        stats: The statistics for the session.
        errors: A list of dictionaries representing errors that occurred.
        warnings: A list of warning messages generated during the session.
        created_at: The timestamp when the session record was created.
        updated_at: The timestamp of the last update to the session record.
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
    def validate_end_time(cls, v, values):
        """Validates that the session's end time is not before its start time.

        Args:
            v: The end time to validate.
            values: The dictionary of other model values.

        Returns:
            The validated end time.
        """
        start_time = values.get('start_time')
        if v and start_time and v < start_time:
            raise ValueError("End time cannot be before start time")
        return v
    
    @property
    def duration(self) -> Optional[float]:
        """Calculates the total duration of the scraping session in seconds.

        Returns:
            The duration in seconds as a float, or None if the session has not ended.
        """
        if self.end_time and self.start_time:
            return (self.end_time - self.start_time).total_seconds()
        return None
    
    @property
    def is_completed(self) -> bool:
        """Checks if the session has reached a terminal state (completed, failed, or cancelled).

        Returns:
            True if the session is completed, False otherwise.
        """
        return self.status in [SessionStatus.COMPLETED, SessionStatus.FAILED, SessionStatus.CANCELLED]
    
    class Config:
        validate_assignment = True
        use_enum_values = True