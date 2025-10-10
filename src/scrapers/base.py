"""
Base abstract scraper interface for Afisha parsers.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional, AsyncIterator
from ..models.event import EventCreate


class AfishaScraper(ABC):
    """Defines the interface for a generic Afisha scraper.

    This abstract base class outlines the essential methods that any concrete
    scraper implementation must provide.
    """
    
    def __init__(self, config: dict = None):
        """Initializes the scraper with an optional configuration dictionary.

        Args:
            config: A dictionary containing configuration parameters for the scraper.
        """
        self.config = config or {}
        
    @abstractmethod
    async def initialize(self) -> None:
        """Performs any setup required for the scraper to run.

        This could include initializing a web driver, setting up a database
        connection, or loading configuration.
        """
        pass
        
    @abstractmethod
    async def cleanup(self) -> None:
        """Cleans up any resources used by the scraper.

        This method should be called after scraping is complete to ensure
        graceful shutdown, such as closing browser windows or database connections.
        """
        pass
        
    @abstractmethod
    async def get_categories(self) -> List[Dict]:
        """Retrieves a list of available event categories from the source.

        Each category should be represented as a dictionary containing at least
        'name', 'title', and 'url'.

        Returns:
            A list of dictionaries, where each dictionary represents a category.
        """
        pass
        
    @abstractmethod
    async def scrape_category(self, category: Dict) -> AsyncIterator[EventCreate]:
        """Scrapes all events from a given category page.

        This method should yield `EventCreate` objects as they are found,
        allowing for asynchronous processing of events.

        Args:
            category: A dictionary representing the category to scrape.

        Yields:
            An `EventCreate` instance for each event found.
        """
        pass
        
    @abstractmethod
    async def scrape_event_details(self, event_url: str) -> Optional[Dict]:
        """Scrapes additional details from an individual event's page.

        Args:
            event_url: The URL of the event page to scrape.

        Returns:
            A dictionary containing the detailed event information, or None if
            the details could not be retrieved.
        """
        pass
        
    async def test_connection(self) -> bool:
        """Tests the scraper's ability to connect to the source and fetch basic data.

        This method provides a simple way to verify that the scraper is configured
        correctly and can access the target website.

        Returns:
            True if the connection is successful, False otherwise.
        """
        try:
            await self.initialize()
            categories = await self.get_categories()
            await self.cleanup()
            return len(categories) > 0
        except Exception:
            return False