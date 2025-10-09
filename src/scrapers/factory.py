"""
Factory for creating appropriate scraper instances.
"""

from typing import Dict, Type
from .base import AfishaScraper
from .afisha.selenium import SeleniumAfishaScraper
from .telegram.web import TelegramChannelScraper
from ..exceptions.scraping import ScrapingError


class ScraperFactory:
    """Factory for creating scraper instances."""
    
    _scrapers: Dict[str, Type[AfishaScraper]] = {
        'selenium': SeleniumAfishaScraper,
        'telegram': TelegramChannelScraper,
    }
    
    @classmethod
    def create_scraper(cls, scraper_type: str, config: dict = None) -> AfishaScraper:
        """
        Create a scraper instance.
        
        Args:
            scraper_type: Type of scraper ('selenium', etc.)
            config: Configuration dictionary
            
        Returns:
            Scraper instance
            
        Raises:
            ScrapingError: If scraper type is not supported
        """
        if scraper_type not in cls._scrapers:
            available = ', '.join(cls._scrapers.keys())
            raise ScrapingError(f"Unsupported scraper type: {scraper_type}. Available: {available}")
        
        scraper_class = cls._scrapers[scraper_type]
        return scraper_class(config=config)
    
    @classmethod
    def register_scraper(cls, name: str, scraper_class: Type[AfishaScraper]) -> None:
        """
        Register a new scraper type.
        
        Args:
            name: Name of the scraper type
            scraper_class: Scraper class
        """
        cls._scrapers[name] = scraper_class
    
    @classmethod
    def get_available_scrapers(cls) -> list:
        """Get list of available scraper types."""
        return list(cls._scrapers.keys())
