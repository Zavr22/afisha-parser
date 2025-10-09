"""
Scrapers package for Yandex Afisha parsing.

This package contains different scraper implementations:
- AfishaScraper: Base abstract scraper interface
- SeleniumScraper: Selenium-based scraper implementation
- ScraperFactory: Factory for creating appropriate scrapers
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
