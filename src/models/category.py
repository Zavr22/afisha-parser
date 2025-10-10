"""Category data models."""

from typing import Optional, List
from pydantic import BaseModel, Field, HttpUrl, field_validator


class CategoryBase(BaseModel):
    """Represents the basic fields of a category.

    Attributes:
        name: The unique identifier for the category (e.g., 'cinema').
        title: The human-readable title of the category (e.g., 'Cinema').
        url: The URL to the category page.
    """
    
    name: str = Field(..., min_length=1, max_length=100, description="Category identifier")
    title: str = Field(..., min_length=1, max_length=200, description="Category display title")
    url: HttpUrl = Field(..., description="Category URL")
    
    @field_validator('name')
    @classmethod
    def validate_name(cls, v):
        """Validates and normalizes the category name.

        The name is converted to lowercase and spaces/hyphens are replaced with underscores.

        Args:
            v: The category name to validate.

        Returns:
            The normalized category name.
        """
        if not v or not v.strip():
            raise ValueError("Category name cannot be empty")
        # Normalize to lowercase with underscores
        return v.strip().lower().replace(' ', '_').replace('-', '_')
    
    @field_validator('title')
    @classmethod
    def validate_title(cls, v):
        """Validates the category title to ensure it is not empty.

        Args:
            v: The category title to validate.

        Returns:
            The stripped category title.
        """
        if not v or not v.strip():
            raise ValueError("Category title cannot be empty")
        return v.strip()


class CategoryCreate(CategoryBase):
    """A model for creating a new category.

    Inherits from `CategoryBase` and adds fields required for creation.

    Attributes:
        description: A description of the category.
        priority: The parsing priority for the category (higher is more important).
        enabled: A flag indicating if the category should be scraped.
    """
    
    description: Optional[str] = Field(None, max_length=1000, description="Category description")
    priority: Optional[int] = Field(0, ge=0, le=100, description="Parsing priority (0-100)")
    enabled: bool = Field(True, description="Whether category is enabled for parsing")


class Category(CategoryBase):
    """Represents a complete category, including metadata.

    Inherits from `CategoryBase` and adds operational and metadata fields.

    Attributes:
        description: A description of the category.
        priority: The parsing priority.
        enabled: Whether the category is active for scraping.
        event_count: The number of events found in this category.
        last_scraped: The timestamp of the last time this category was scraped.
    """
    
    description: Optional[str] = Field(None, max_length=1000)
    priority: int = Field(0, ge=0, le=100)
    enabled: bool = Field(True)
    
    # Metadata
    event_count: Optional[int] = Field(0, ge=0, description="Number of events in category")
    last_scraped: Optional[str] = Field(None, description="Last scraping timestamp")
    
    class Config:
        validate_assignment = True


class Selection(BaseModel):
    """Represents a subcategory or a curated selection within a main category.

    Attributes:
        name: The name of the selection.
        url: The URL of the selection page.
        category: The name of the parent category this selection belongs to.
    """
    
    name: str = Field(..., min_length=1, max_length=200, description="Selection name")
    url: HttpUrl = Field(..., description="Selection URL")
    category: str = Field(..., description="Parent category name")
    
    @field_validator('name')
    @classmethod
    def validate_name(cls, v):
        """Validates the selection name to ensure it is not empty.

        Args:
            v: The selection name to validate.

        Returns:
            The stripped selection name.
        """
        if not v or not v.strip():
            raise ValueError("Selection name cannot be empty")
        return v.strip()
    
    class Config:
        validate_assignment = True
