"""
Scraping Exceptions Compatibility Layer.

This module provides a set of exceptions for common scraping issues, acting
as a compatibility layer by re-exporting exceptions from other modules
under new aliases. This can be useful for maintaining a consistent API
for consumers of the scraping module.

Exports:
    - ScrapingError: Alias for `ScraperException`.
    - CaptchaError: Alias for `CaptchaException`.
    - RateLimitError: Alias for `RateLimitException`.
    - ParseError: Alias for `ParsingException`.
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
