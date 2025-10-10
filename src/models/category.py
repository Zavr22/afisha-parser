"""Category data models."""

from typing import Optional, List
from pydantic import BaseModel, Field, HttpUrl, field_validator


class CategoryBase(BaseModel):
    """
    A base model representing a category of events.

    This model includes the essential information to identify and access a category
    on the source website.

    Attributes:
        name: A unique identifier for the category (e.g., 'cinema', 'theatre').
              This is often derived from the URL slug.
        title: The human-readable title of the category (e.g., 'Cinema', 'Theatre').
        url: The absolute URL to the category's main page.
    """
    
    name: str = Field(..., min_length=1, max_length=100, description="Category identifier")
    title: str = Field(..., min_length=1, max_length=200, description="Category display title")
    url: HttpUrl = Field(..., description="Category URL")
    
    @field_validator('name')
    @classmethod
    def validate_name(cls, v: str) -> str:
        """
        Validates and normalizes the category name.

        The name is converted to lowercase and spaces/hyphens are replaced with
        underscores.

        Args:
            v: The category name to validate.

        Returns:
            The normalized category name.

        Raises:
            ValueError: If the name is empty or contains only whitespace.
        """
        if not v or not v.strip():
            raise ValueError("Category name cannot be empty")
        # Normalize to lowercase with underscores
        return v.strip().lower().replace(' ', '_').replace('-', '_')
    
    @field_validator('title')
    @classmethod
    def validate_title(cls, v: str) -> str:
        """
        Validates the category title.

        Args:
            v: The category title to validate.

        Returns:
            The stripped category title.

        Raises:
            ValueError: If the title is empty or contains only whitespace.
        """
        if not v or not v.strip():
            raise ValueError("Category title cannot be empty")
        return v.strip()


class CategoryCreate(CategoryBase):
    """
    A model for creating a new category in the system.

    This model extends `CategoryBase` with fields that are typically set upon
    creation.

    Attributes:
        description: An optional, brief description of the category.
        priority: A numerical priority for parsing, where a higher number
                  indicates higher priority.
        enabled: A boolean flag indicating whether the category is active and
                 should be included in parsing runs.
    """
    
    description: Optional[str] = Field(None, max_length=1000, description="Category description")
    priority: Optional[int] = Field(0, ge=0, le=100, description="Parsing priority (0-100)")
    enabled: bool = Field(True, description="Whether category is enabled for parsing")


class Category(CategoryBase):
    """
    A complete category model representing a category stored in the database.

    This model extends `CategoryBase` with metadata fields that are tracked
    during the scraping process.

    Attributes:
        description: An optional, brief description of the category.
        priority: A numerical priority for parsing.
        enabled: A flag indicating if the category is active for parsing.
        event_count: The number of events currently associated with this category.
        last_scraped: The timestamp of the last successful scrape for this category.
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
    """
    A model representing a subcategory or a curated "selection" within a main category.

    For example, a "Theatre" category might have selections like "Ballet" or
    "Musicals".

    Attributes:
        name: The name of the selection (e.g., 'Ballet').
        url: The absolute URL to the selection's page.
        category: The name of the parent category this selection belongs to.
    """
    
    name: str = Field(..., min_length=1, max_length=200, description="Selection name")
    url: HttpUrl = Field(..., description="Selection URL")
    category: str = Field(..., description="Parent category name")
    
    @field_validator('name')
    @classmethod
    def validate_name(cls, v: str) -> str:
        """
        Validates the selection name.

        Args:
            v: The selection name to validate.

        Returns:
            The stripped selection name.

        Raises:
            ValueError: If the name is empty or contains only whitespace.
        """
        if not v or not v.strip():
            raise ValueError("Selection name cannot be empty")
        return v.strip()
    
    class Config:
        validate_assignment = True
