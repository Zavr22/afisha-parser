"""Event data models."""

from datetime import datetime
from typing import Optional, List, Dict, Any, Annotated
from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator, BeforeValidator
from bson import ObjectId


def validate_object_id(v: Any) -> ObjectId:
    """Validates if a value can be converted to a BSON ObjectId.

    Args:
        v: The value to validate.

    Raises:
        ValueError: If the value is not a valid ObjectId.

    Returns:
        The validated ObjectId.
    """
    if isinstance(v, ObjectId):
        return v
    if ObjectId.is_valid(v):
        return ObjectId(v)
    raise ValueError("Invalid ObjectId")


# Pydantic v2 compatible ObjectId type
PyObjectId = Annotated[ObjectId, BeforeValidator(validate_object_id)]


class EventBase(BaseModel):
    """Represents the basic fields of an event.

    This model includes fields that are common to both newly created events and
    events retrieved from the database.

    Attributes:
        title: The main title of the event.
        url: The URL of the event page.
        category: The category the event belongs to (e.g., 'cinema', 'theatre').
        description: A short description of the event.
        date: A string representation of the event's date(s).
        price: A string representation of the event's price range.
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
    def validate_title(cls, v):
        """Validates and strips whitespace from the event title.

        Args:
            v: The title to validate.

        Returns:
            The cleaned title.
        """
        if not v or not v.strip():
            raise ValueError("Title cannot be empty")
        return v.strip()
    
    @field_validator('category')
    @classmethod
    def validate_category(cls, v):
        """Validates and normalizes the event category.

        Converts the category to lowercase and replaces spaces with underscores.

        Args:
            v: The category to validate.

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
    def validate_description(cls, v):
        """Strips whitespace from the event description.

        Args:
            v: The description to clean.

        Returns:
            The cleaned description or None.
        """
        if v:
            return v.strip()
        return v
    
    class Config:
        """Pydantic configuration."""
        json_encoders = {ObjectId: str}
        validate_assignment = True


class EventCreate(EventBase):
    """A model for creating a new event before it is saved to the database.

    Inherits from `EventBase` and adds fields that are available during creation.

    Attributes:
        full_title: The full, unabbreviated title of the event.
        full_description: The complete description of the event.
        prices: A list of specific price points or ranges.
        dates: A list of specific dates or date ranges for the event.
        has_schedule: A flag indicating if the event has a detailed schedule.
    """
    
    # Additional fields for creation
    full_title: Optional[str] = Field(None, max_length=1000, description="Full event title")
    full_description: Optional[str] = Field(None, max_length=5000, description="Full event description")
    prices: Optional[List[str]] = Field(None, description="List of prices")
    dates: Optional[List[str]] = Field(None, description="List of dates")
    has_schedule: Optional[bool] = Field(False, description="Whether event has detailed schedule")
    
    @field_validator('prices')
    @classmethod
    def validate_prices(cls, v):
        """Validates and cleans the list of prices.

        Removes empty strings and strips whitespace from each price.

        Args:
            v: The list of prices.

        Returns:
            A cleaned list of prices or None.
        """
        if v:
            return [price.strip() for price in v if price and price.strip()]
        return v
    
    @field_validator('dates')
    @classmethod
    def validate_dates(cls, v):
        """Validates and cleans the list of dates.

        Removes empty strings and strips whitespace from each date.

        Args:
            v: The list of dates.

        Returns:
            A cleaned list of dates or None.
        """
        if v:
            return [date.strip() for date in v if date and date.strip()]
        return v


class EventUpdate(BaseModel):
    """A model for updating an existing event in the database.

    All fields are optional, allowing for partial updates.

    Attributes:
        title: The updated event title.
        description: The updated event description.
        date: The updated event date string.
        price: The updated event price string.
        venue: The updated event venue.
        image: The updated event image URL.
        updated_at: The timestamp of the update.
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
    """Represents a complete event object as stored in the database.

    Inherits from `EventBase` and includes database-specific fields like `_id`
    and metadata.

    Attributes:
        id: The unique BSON ObjectId of the event in the database.
        scraped_at: The timestamp when the event was first scraped.
        updated_at: The timestamp of the last update to the event.
        full_title: The full event title.
        full_description: The full event description.
        prices: A list of prices.
        dates: A list of dates.
        has_schedule: A flag for a detailed schedule.
        scraping_session_id: The ID of the session that scraped this event.
        processing_metadata: A dictionary for storing any extra metadata.
    """
    
    id: Optional[ObjectId] = Field(default=None, alias="_id")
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
        """Sets the `updated_at` timestamp before validation.

        If `updated_at` is not provided, it defaults to the `scraped_at` time.

        Args:
            values: The dictionary of values to validate.

        Returns:
            The updated dictionary of values.
        """
        if isinstance(values, dict):
            if 'updated_at' not in values:
                values['updated_at'] = values.get('scraped_at', datetime.utcnow())
        return values