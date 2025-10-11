"""
Custom Exceptions Package.

This package consolidates all custom exceptions used throughout the application,
organizing them into domain-specific modules:

- `scraper_exceptions`: For errors related to web scraping activities.
- `database_exceptions`: For errors related to database operations.
- `service_exceptions`: For errors occurring in the business logic or service layer.

This centralized approach makes it easier to manage and handle errors consistently.

"""

from .scraper_exceptions import (
    ScraperException,
    CaptchaException,
    NavigationException,
    ParsingException,
    ElementNotFoundException,
    TimeoutException,
)
from .database_exceptions import (
    DatabaseException,
    ConnectionException,
    DuplicateEventException,
    ValidationException,
)
from .service_exceptions import (
    ServiceException,
    ConfigurationException,
    RateLimitException,
)

__all__ = [
    "ScraperException",
    "CaptchaException",
    "NavigationException",
    "ParsingException",
    "ElementNotFoundException",
    "TimeoutException",
    "DatabaseException",
    "ConnectionException",
    "DuplicateEventException",
    "ValidationException",
    "ServiceException",
    "ConfigurationException",
    "RateLimitException",
]