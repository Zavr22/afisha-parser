"""
Factory for creating appropriate scraper instances.
"""

from typing import Dict, Type
from .base import AfishaScraper
from .afisha.selenium import SeleniumAfishaScraper
from .telegram.web import TelegramChannelScraper
from ..exceptions.scraping import ScrapingError


class ScraperFactory:
    """A factory class for creating and managing different types of scrapers.

    This factory allows for the dynamic creation of scraper instances based on a
    given type, and it also provides a mechanism to register new scraper types.
    """
    
    _scrapers: Dict[str, Type[AfishaScraper]] = {
        'selenium': SeleniumAfishaScraper,
        'telegram': TelegramChannelScraper,
    }
    
    @classmethod
    def create_scraper(cls, scraper_type: str, config: dict = None) -> AfishaScraper:
        """Creates an instance of a specified scraper type.

        Args:
            scraper_type: The type of scraper to create (e.g., 'selenium', 'telegram').
            config: An optional dictionary of configuration parameters for the scraper.

        Returns:
            An instance of the requested scraper.

        Raises:
            ScrapingError: If the specified scraper type is not registered.
        """
        if scraper_type not in cls._scrapers:
            available = ', '.join(cls._scrapers.keys())
            raise ScrapingError(f"Unsupported scraper type: {scraper_type}. Available: {available}")
        
        scraper_class = cls._scrapers[scraper_type]
        return scraper_class(config=config)
    
    @classmethod
    def register_scraper(cls, name: str, scraper_class: Type[AfishaScraper]) -> None:
        """Registers a new scraper type with the factory.

        This allows for extending the factory with custom scraper implementations.

        Args:
            name: The name to be used as the identifier for the new scraper type.
            scraper_class: The class of the scraper to register.
        """
        cls._scrapers[name] = scraper_class
    
    @classmethod
    def get_available_scrapers(cls) -> list:
        """Returns a list of the names of all available scraper types.

        Returns:
            A list of strings, where each string is a registered scraper type.
        """
        return list(cls._scrapers.keys())
