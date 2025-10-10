"""Event data models."""

from datetime import datetime
from typing import Optional, List, Dict, Any, Annotated
from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator, BeforeValidator
from bson import ObjectId


def validate_object_id(v: Any) -> ObjectId:
    """
    Validates if a value can be converted to a BSON ObjectId.

    This function is used as a Pydantic `BeforeValidator` to allow passing
    string representations of ObjectIds to models.

    Args:
        v: The value to validate.

    Returns:
        The validated ObjectId.

    Raises:
        ValueError: If the value is not a valid ObjectId.
    """
    if isinstance(v, ObjectId):
        return v
    if ObjectId.is_valid(v):
        return ObjectId(v)
    raise ValueError("Invalid ObjectId")


# Pydantic v2 compatible ObjectId type
PyObjectId = Annotated[ObjectId, BeforeValidator(validate_object_id)]


class EventBase(BaseModel):
    """
    A base model for an event, containing common fields.

    This model captures the core information scraped from an event listing.

    Attributes:
        title: The main title of the event.
        url: The URL to the event's details page.
        category: The category the event belongs to (e.g., 'cinema', 'theatre').
        description: A short description or summary of the event.
        date: A string representation of the event's date(s).
        price: A string representation of the ticket price range.
        venue: The name of the venue where the event takes place.
        image: The URL of the event's poster or main image.
    """
    
    title: str = Field(..., min_length=1, max_length=500, description="Event title")
    url: HttpUrl = Field(..., description="Event URL")
    category: str = Field(..., min_length=1, max_length=100, description="Event category")
    description: Optional[str] = Field(None, max_length=2000, description="Event description")
    date: Optional[str] = Field(None, max_length=200, description="Event date as string")
    price: Optional[str] = Field(None, max_length=200, description="Event price")
    venue: Optional[str] = Field(None, max_length=300, description="Event venue")
    image: Optional[HttpUrl] = Field(None, description="Event image URL")
    
    @field_validator('title')
    @classmethod
    def validate_title(cls, v: str) -> str:
        """
        Validates and cleans the event title.

        Args:
            v: The title string.

        Returns:
            The stripped title.

        Raises:
            ValueError: If the title is empty or contains only whitespace.
        """
        if not v or not v.strip():
            raise ValueError("Title cannot be empty")
        return v.strip()
    
    @field_validator('category')
    @classmethod
    def validate_category(cls, v: str) -> str:
        """
        Validates and normalizes the event category.

        Known categories are normalized to lowercase. Unknown categories are
        also accepted and normalized to lowercase with underscores.

        Args:
            v: The category string.

        Returns:
            The normalized category string.
        """
        allowed_categories = {
            'cinema', 'theatre', 'concert', 'standup', 
            'exhibition', 'kids', 'sport', 'dance', 'other'
        }
        if v.lower() not in allowed_categories:
            # Allow any category but normalize it
            return v.lower().replace(' ', '_')
        return v.lower()
    
    @field_validator('description')
    @classmethod
    def validate_description(cls, v: Optional[str]) -> Optional[str]:
        """
        Cleans the event description by stripping whitespace.

        Args:
            v: The description string.

        Returns:
            The stripped description or None.
        """
        if v:
            return v.strip()
        return v
    
    class Config:
        """Pydantic configuration."""
        json_encoders = {ObjectId: str}
        validate_assignment = True


class EventCreate(EventBase):
    """
    A model used for creating new events.

    This model extends `EventBase` with additional fields that are typically
    available when parsing a detailed event page.

    Attributes:
        full_title: The full, unabbreviated title of the event.
        full_description: The complete description of the event.
        prices: A list of specific price points or ranges.
        dates: A list of specific dates and times for the event.
        has_schedule: A flag indicating if a detailed session schedule is available.
    """
    
    # Additional fields for creation
    full_title: Optional[str] = Field(None, max_length=1000, description="Full event title")
    full_description: Optional[str] = Field(None, max_length=5000, description="Full event description")
    prices: Optional[List[str]] = Field(None, description="List of prices")
    dates: Optional[List[str]] = Field(None, description="List of dates")
    has_schedule: Optional[bool] = Field(False, description="Whether event has detailed schedule")
    
    @field_validator('prices')
    @classmethod
    def validate_prices(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        """
        Validates and cleans a list of price strings.

        Args:
            v: A list of price strings.

        Returns:
            A cleaned list of price strings with empty values removed.
        """
        if v:
            return [price.strip() for price in v if price and price.strip()]
        return v
    
    @field_validator('dates')
    @classmethod
    def validate_dates(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        """
        Validates and cleans a list of date strings.

        Args:
            v: A list of date strings.

        Returns:
            A cleaned list of date strings with empty values removed.
        """
        if v:
            return [date.strip() for date in v if date and date.strip()]
        return v


class EventUpdate(BaseModel):
    """
    A model used for updating existing events in the database.

    All fields are optional, allowing for partial updates of an event.

    Attributes:
        title: The updated event title.
        description: The updated event description.
        date: The updated event date string.
        price: The updated event price string.
        venue: The updated event venue.
        image: The updated event image URL.
        updated_at: The timestamp of the update. Defaults to the current time.
    """
    
    title: Optional[str] = Field(None, min_length=1, max_length=500)
    description: Optional[str] = Field(None, max_length=2000)
    date: Optional[str] = Field(None, max_length=200)
    price: Optional[str] = Field(None, max_length=200)
    venue: Optional[str] = Field(None, max_length=300)
    image: Optional[HttpUrl] = None
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    
    class Config:
        validate_assignment = True


class Event(EventBase):
    """
    A complete event model representing an event document in the database.

    This model includes all fields from `EventCreate` plus database-specific
    metadata.

    Attributes:
        id: The unique identifier of the event in the database (MongoDB ObjectId).
        scraped_at: The timestamp when the event was first scraped.
        updated_at: The timestamp when the event was last updated.
        full_title: The full, unabbreviated title of the event.
        full_description: The complete description of the event.
        prices: A list of specific price points or ranges.
        dates: A list of specific dates and times for the event.
        has_schedule: A flag indicating if a detailed session schedule is available.
        scraping_session_id: The ID of the scraping session that collected this event.
        processing_metadata: A dictionary for storing any additional metadata.
    """
    
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    scraped_at: datetime = Field(default_factory=datetime.utcnow, description="When event was scraped")
    updated_at: Optional[datetime] = Field(None, description="When event was last updated")
    
    # Extended fields
    full_title: Optional[str] = Field(None, max_length=1000)
    full_description: Optional[str] = Field(None, max_length=5000)
    prices: Optional[List[str]] = Field(None)
    dates: Optional[List[str]] = Field(None)
    has_schedule: Optional[bool] = Field(False)
    
    # Metadata
    scraping_session_id: Optional[str] = Field(None, description="ID of scraping session")
    processing_metadata: Optional[Dict[str, Any]] = Field(None, description="Processing metadata")
    
    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}
        
    @model_validator(mode='before')
    @classmethod
    def set_updated_at(cls, values):
        """
        Sets the `updated_at` timestamp if it's not already provided.

        Defaults to the `scraped_at` time if available, otherwise to the
        current UTC time.

        Args:
            values: The model's data.

        Returns:
            The model's data with `updated_at` set if needed.
        """
        if isinstance(values, dict):
            if 'updated_at' not in values:
                values['updated_at'] = values.get('scraped_at', datetime.utcnow())
        return values