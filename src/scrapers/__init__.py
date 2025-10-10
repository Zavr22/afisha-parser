"""
Web Scrapers Package.

This package is responsible for all the web scraping logic. It is designed
to be modular, with a clear separation between the scraper interface, concrete
implementations for different websites, and a factory for creating scraper instances.

Key components:
- `base.py`: Defines the `AfishaScraper` abstract base class, which provides
  the contract that all scraper implementations must follow.
- `factory.py`: Contains the `ScraperFactory`, a centralized point for
  instantiating the correct scraper based on a given type.
- `afisha/`: A subpackage containing scrapers specifically for the
  Yandex.Afisha website.
- `telegram/`: A subpackage for scrapers related to Telegram.

This structure allows for easy addition of new scrapers for different sources
without modifying the core application logic that uses them.
"""

from .base import AfishaScraper
from .afisha.selenium import SeleniumAfishaScraper
from .telegram.web import TelegramChannelScraper
from .factory import ScraperFactory

__all__ = [
    'AfishaScraper',
    'SeleniumAfishaScraper', 
    'TelegramChannelScraper',
    'ScraperFactory'
]
