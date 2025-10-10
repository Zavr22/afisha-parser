"""
Defines the abstract base class for all scrapers in the application.

This module provides the `AfishaScraper` abstract base class (ABC), which
establishes a common interface that all concrete scraper implementations
(e.g., for different websites or APIs) must follow. This ensures consistency
and allows the application's service layer to interact with any scraper
in a uniform way.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional, AsyncIterator
from ..models.event import EventCreate


class AfishaScraper(ABC):
    """
    An abstract base class that defines the contract for all scrapers.

    Any class that scrapes event data from a source must inherit from this
    class and implement all its abstract methods. This ensures that the core
    scraping logic can be swapped out or extended easily.
    """
    
    def __init__(self, config: dict = None):
        """
        Initializes the scraper with an optional configuration dictionary.

        Args:
            config: A dictionary containing scraper-specific configuration.
                    Defaults to an empty dictionary if not provided.
        """
        self.config = config or {}
        
    @abstractmethod
    async def initialize(self) -> None:
        """
        Performs any necessary setup for the scraper.

        This could include initializing a web browser, setting up a database
        connection, or logging into a service. This method is called before
        any scraping operations begin.
        """
        pass
        
    @abstractmethod
    async def cleanup(self) -> None:
        """
        Cleans up any resources used by the scraper.

        This is called after all scraping operations are complete. It should
        handle tasks like closing browser instances or network connections.
        """
        pass
        
    @abstractmethod
    async def get_categories(self) -> List[Dict]:
        """
        Retrieves a list of available event categories from the source.

        Each category should be represented as a dictionary containing at least
        'name', 'title', and 'url'.
        
        Returns:
            A list of dictionaries, where each dictionary represents a category.
        """
        pass
        
    @abstractmethod
    async def scrape_category(self, category: Dict) -> AsyncIterator[EventCreate]:
        """
        Scrapes all events from a given category page.

        This method should be an asynchronous generator that yields `EventCreate`
        objects as it finds them on the page.
        
        Args:
            category: A dictionary representing the category to scrape,
                      containing 'name', 'title', and 'url'.
            
        Yields:
            An `EventCreate` instance for each event found.
        """
        # The 'if False: yield' construct is a way to satisfy the type checker
        # that this is a generator, even though the ABC implementation is empty.
        if False:
            yield
        
    @abstractmethod
    async def scrape_event_details(self, event_url: str) -> Optional[Dict]:
        """
        Scrapes detailed information from a single event's page.
        
        Args:
            event_url: The URL of the event's detail page.
            
        Returns:
            A dictionary containing detailed event information, or None if
            scraping fails or the page is invalid.
        """
        pass
        
    async def test_connection(self) -> bool:
        """
        Performs a simple test to verify that the scraper can connect to the
        source and retrieve basic information.

        This default implementation initializes the scraper, attempts to get
        categories, and then cleans up.
        
        Returns:
            True if the scraper can successfully fetch categories, False otherwise.
        """
        try:
            await self.initialize()
            categories = await self.get_categories()
            await self.cleanup()
            return len(categories) > 0
        except Exception:
            return False