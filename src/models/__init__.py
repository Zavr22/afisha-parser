"""Data models for the Afisha parser."""

from .event import Event, EventCreate, EventUpdate
from .category import Category, CategoryCreate
from .session import ScrapingSession, ScrapingSessionCreate, ScrapingStats

__all__ = [
    "Event",
    "EventCreate", 
    "EventUpdate",
    "Category",
    "CategoryCreate",
    "ScrapingSession",
    "ScrapingSessionCreate",
    "ScrapingStats",
]