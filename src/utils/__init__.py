"""
Utilities Package for the Application Core.

This package brings together a collection of common, reusable modules that provide
foundational functionalities for the application's core logic. It includes
helpers for logging, retry mechanisms, rate limiting, text processing, URL
manipulation, and data validation.

By centralizing these utilities, the package promotes code reuse and separation
of concerns, allowing the main application components to focus on their specific
business logic.

Key exports:
- `logging`: For structured, configurable logging.
- `retry`: For handling transient errors with backoff strategies.
- `rate_limiter`: For controlling the rate of outbound requests.
- `text_processing`: For cleaning and extracting information from strings.
- `url_utils`: For normalizing, validating, and manipulating URLs.
- `validators`: For validating data structures against defined rules.
"""

from .logging import setup_logging, get_logger, LoggerMixin
from .retry import retry_with_backoff, RetryConfig
from .rate_limiter import RateLimiter
from .text_processing import clean_text, normalize_whitespace, extract_price, extract_date
from .url_utils import normalize_url, is_valid_url, extract_domain
from .validators import validate_event_data, sanitize_html

__all__ = [
    "setup_logging",
    "get_logger",
    "LoggerMixin",
    "retry_with_backoff",
    "RetryConfig",
    "RateLimiter",
    "clean_text",
    "normalize_whitespace", 
    "extract_price",
    "extract_date",
    "normalize_url",
    "is_valid_url",
    "extract_domain",
    "validate_event_data",
    "sanitize_html",
]