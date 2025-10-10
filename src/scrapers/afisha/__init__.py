"""
This package contains scraper implementations specific to the Yandex.Afisha website.

It exports the primary scraper class for use by the scraper factory.
"""

from .selenium import SeleniumAfishaScraper

__all__ = [
    "SeleniumAfishaScraper",
]

