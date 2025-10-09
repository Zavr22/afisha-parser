"""Category data models."""

from typing import Optional, List
from pydantic import BaseModel, Field, HttpUrl, field_validator


class CategoryBase(BaseModel):
    """Base category model."""
    
    name: str = Field(..., min_length=1, max_length=100, description="Category identifier")
    title: str = Field(..., min_length=1, max_length=200, description="Category display title")
    url: HttpUrl = Field(..., description="Category URL")
    
    @field_validator('name')
    @classmethod
    def validate_name(cls, v):
        """Validate and normalize category name."""
        if not v or not v.strip():
            raise ValueError("Category name cannot be empty")
        # Normalize to lowercase with underscores
        return v.strip().lower().replace(' ', '_').replace('-', '_')
    
    @field_validator('title')
    @classmethod
    def validate_title(cls, v):
        """Validate category title."""
        if not v or not v.strip():
            raise ValueError("Category title cannot be empty")
        return v.strip()


class CategoryCreate(CategoryBase):
    """Model for creating categories."""
    
    description: Optional[str] = Field(None, max_length=1000, description="Category description")
    priority: Optional[int] = Field(0, ge=0, le=100, description="Parsing priority (0-100)")
    enabled: bool = Field(True, description="Whether category is enabled for parsing")


class Category(CategoryBase):
    """Complete category model."""
    
    description: Optional[str] = Field(None, max_length=1000)
    priority: int = Field(0, ge=0, le=100)
    enabled: bool = Field(True)
    
    # Metadata
    event_count: Optional[int] = Field(0, ge=0, description="Number of events in category")
    last_scraped: Optional[str] = Field(None, description="Last scraping timestamp")
    
    class Config:
        validate_assignment = True


class Selection(BaseModel):
    """Model for category selections/subcategories."""
    
    name: str = Field(..., min_length=1, max_length=200, description="Selection name")
    url: HttpUrl = Field(..., description="Selection URL")
    category: str = Field(..., description="Parent category name")
    
    @field_validator('name')
    @classmethod
    def validate_name(cls, v):
        if not v or not v.strip():
            raise ValueError("Selection name cannot be empty")
        return v.strip()
    
    class Config:
        validate_assignment = True
