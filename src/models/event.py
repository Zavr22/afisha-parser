"""Event data models."""

from datetime import datetime
from typing import Optional, List, Dict, Any, Annotated
from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator, BeforeValidator
from bson import ObjectId


def validate_object_id(v: Any) -> ObjectId:
    """Validate ObjectId."""
    if isinstance(v, ObjectId):
        return v
    if ObjectId.is_valid(v):
        return ObjectId(v)
    raise ValueError("Invalid ObjectId")


# Pydantic v2 compatible ObjectId type
PyObjectId = Annotated[ObjectId, BeforeValidator(validate_object_id)]


class EventBase(BaseModel):
    """Base event model with common fields."""
    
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
        """Validate and clean title."""
        if not v or not v.strip():
            raise ValueError("Title cannot be empty")
        return v.strip()
    
    @field_validator('category')
    @classmethod
    def validate_category(cls, v):
        """Validate category."""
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
        """Clean description."""
        if v:
            return v.strip()
        return v
    
    class Config:
        """Pydantic configuration."""
        json_encoders = {ObjectId: str}
        validate_assignment = True


class EventCreate(EventBase):
    """Model for creating new events."""
    
    # Additional fields for creation
    full_title: Optional[str] = Field(None, max_length=1000, description="Full event title")
    full_description: Optional[str] = Field(None, max_length=5000, description="Full event description")
    prices: Optional[List[str]] = Field(None, description="List of prices")
    dates: Optional[List[str]] = Field(None, description="List of dates")
    has_schedule: Optional[bool] = Field(False, description="Whether event has detailed schedule")
    
    @field_validator('prices')
    @classmethod
    def validate_prices(cls, v):
        """Validate prices list."""
        if v:
            return [price.strip() for price in v if price and price.strip()]
        return v
    
    @field_validator('dates')
    @classmethod
    def validate_dates(cls, v):
        """Validate dates list."""
        if v:
            return [date.strip() for date in v if date and date.strip()]
        return v


class EventUpdate(BaseModel):
    """Model for updating existing events."""
    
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
    """Complete event model with database fields."""
    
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
        """Set updated_at if not provided."""
        if isinstance(values, dict):
            if 'updated_at' not in values:
                values['updated_at'] = values.get('scraped_at', datetime.utcnow())
        return values