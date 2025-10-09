"""Custom exceptions for the Afisha parser."""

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