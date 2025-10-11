"""
A factory for creating scraper instances based on a given type.

This module provides a centralized point for instantiating different scraper
classes. It uses a registration pattern, allowing new scrapers to be added
dynamically. This decouples the client code from the concrete scraper
implementations, making the system more modular and extensible.
"""

from typing import Dict, Type
from .base import AfishaScraper
from .afisha.selenium import SeleniumAfishaScraper
from .telegram.web import TelegramChannelScraper
from ..exceptions.scraping import ScrapingError


class ScraperFactory:
    """
    A factory class responsible for creating scraper instances.

    This class maintains a registry of available scraper types and provides
    a method to create an instance of a specific scraper by name.
    """
    
    _scrapers: Dict[str, Type[AfishaScraper]] = {
        'selenium': SeleniumAfishaScraper,
        'telegram': TelegramChannelScraper,
    }
    
    @classmethod
    def create_scraper(cls, scraper_type: str, config: dict = None) -> AfishaScraper:
        """
        Creates and returns a scraper instance of the specified type.

        This is the primary method for obtaining a scraper. It looks up the
        scraper type in its registry and returns an initialized instance.
        
        Args:
            scraper_type: The type of scraper to create (e.g., 'selenium', 'telegram').
            config: An optional configuration dictionary to pass to the
                    scraper's constructor.
            
        Returns:
            An instance of a class that inherits from `AfishaScraper`.
            
        Raises:
            ScrapingError: If the requested `scraper_type` is not registered.
        """
        if scraper_type not in cls._scrapers:
            available = ', '.join(cls._scrapers.keys())
            raise ScrapingError(f"Unsupported scraper type: {scraper_type}. Available: {available}")
        
        scraper_class = cls._scrapers[scraper_type]
        return scraper_class(config=config)
    
    @classmethod
    def register_scraper(cls, name: str, scraper_class: Type[AfishaScraper]) -> None:
        """
        Registers a new scraper type with the factory.

        This method allows for dynamically extending the factory with new
        scraper implementations at runtime.
        
        Args:
            name: The string identifier for the new scraper type.
            scraper_class: The class of the scraper to register. It must be a
                           subclass of `AfishaScraper`.
        """
        cls._scrapers[name] = scraper_class
    
    @classmethod
    def get_available_scrapers(cls) -> list:
        """
        Returns a list of all registered scraper types.

        Returns:
            A list of strings, where each string is the name of an available scraper.
        """
        return list(cls._scrapers.keys())
