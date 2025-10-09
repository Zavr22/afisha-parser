"""
Base abstract scraper interface for Afisha parsers.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional, AsyncIterator
from ..models.event import EventCreate


class AfishaScraper(ABC):
    """Abstract base class for Afisha scrapers."""
    
    def __init__(self, config: dict = None):
        """Initialize scraper with configuration."""
        self.config = config or {}
        
    @abstractmethod
    async def initialize(self) -> None:
        """Initialize the scraper (setup browser, connections, etc.)."""
        pass
        
    @abstractmethod
    async def cleanup(self) -> None:
        """Cleanup resources (close browser, connections, etc.)."""
        pass
        
    @abstractmethod
    async def get_categories(self) -> List[Dict]:
        """
        Get available event categories.
        
        Returns:
            List of category dictionaries with 'name', 'title', 'url'
        """
        pass
        
    @abstractmethod
    async def scrape_category(self, category: Dict) -> AsyncIterator[EventCreate]:
        """
        Scrape events from a category.
        
        Args:
            category: Category dictionary with 'name', 'title', 'url'
            
        Yields:
            EventCreate instances
        """
        pass
        
    @abstractmethod
    async def scrape_event_details(self, event_url: str) -> Optional[Dict]:
        """
        Scrape detailed information from an event page.
        
        Args:
            event_url: URL of the event page
            
        Returns:
            Dictionary with detailed event information or None if failed
        """
        pass
        
    async def test_connection(self) -> bool:
        """
        Test if scraper can connect and work properly.
        
        Returns:
            True if connection is working, False otherwise
        """
        try:
            await self.initialize()
            categories = await self.get_categories()
            await self.cleanup()
            return len(categories) > 0
        except Exception:
            return False