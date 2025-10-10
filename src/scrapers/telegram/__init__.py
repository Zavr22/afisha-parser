"""
This package contains scraper implementations for Telegram.

Currently, it includes a scraper for public channel web pages (`t.me/s/...`).
It exports the primary scraper class for use by the scraper factory.
"""

from .web import TelegramChannelScraper

__all__ = [
    "TelegramChannelScraper",
]

