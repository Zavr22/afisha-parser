"""A compatibility layer for scraping-related exceptions.

This module re-exports exceptions from other modules, often with new aliases,
to provide a stable interface for other parts of the application. This helps
to decouple the application from the specific exception types used in the
scraping and service modules.
"""

from .scraper_exceptions import (
    ScraperException as ScrapingError,
    CaptchaException as CaptchaError,
    ParsingException as ParseError,
)
from .service_exceptions import RateLimitException as RateLimitError

__all__ = [
    'ScrapingError',
    'CaptchaError',
    'RateLimitError',
    'ParseError',
]
