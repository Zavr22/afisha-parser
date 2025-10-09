"""Scraping exceptions - compatibility layer."""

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
