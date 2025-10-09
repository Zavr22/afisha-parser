"""Scraping session data models."""

from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, validator
from enum import Enum


class SessionStatus(str, Enum):
    """Scraping session status."""
    
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ScrapingStats(BaseModel):
    """Statistics for a scraping session."""
    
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
        """Ensure new events doesn't exceed total events."""
        total = values.get('total_events_found', 0)
        if v > total:
            raise ValueError("New events cannot exceed total events found")
        return v
    
    @property
    def success_rate(self) -> float:
        """Calculate success rate as percentage."""
        if self.total_events_found == 0:
            return 100.0
        return (self.new_events_saved / self.total_events_found) * 100
    
    class Config:
        validate_assignment = True


class ScrapingSessionBase(BaseModel):
    """Base scraping session model."""
    
    status: SessionStatus = Field(SessionStatus.PENDING, description="Session status")
    start_time: datetime = Field(default_factory=datetime.utcnow, description="Session start time")
    config_snapshot: Optional[Dict[str, Any]] = Field(None, description="Configuration used for session")
    
    
class ScrapingSessionCreate(ScrapingSessionBase):
    """Model for creating scraping sessions."""
    
    user_agent: Optional[str] = Field(None, description="User agent used for scraping")
    headless_mode: bool = Field(True, description="Whether browser ran in headless mode")
    categories_to_scrape: Optional[List[str]] = Field(None, description="Categories to scrape")


class ScrapingSession(ScrapingSessionBase):
    """Complete scraping session model."""
    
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
        """Ensure end time is after start time."""
        start_time = values.get('start_time')
        if v and start_time and v < start_time:
            raise ValueError("End time cannot be before start time")
        return v
    
    @property
    def duration(self) -> Optional[float]:
        """Calculate session duration in seconds."""
        if self.end_time and self.start_time:
            return (self.end_time - self.start_time).total_seconds()
        return None
    
    @property
    def is_completed(self) -> bool:
        """Check if session is completed."""
        return self.status in [SessionStatus.COMPLETED, SessionStatus.FAILED, SessionStatus.CANCELLED]
    
    class Config:
        validate_assignment = True
        use_enum_values = True