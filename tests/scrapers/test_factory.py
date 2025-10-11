import pytest
from src.scrapers.factory import ScraperFactory
from src.scrapers.afisha.selenium import SeleniumAfishaScraper
from src.scrapers.telegram.web import TelegramChannelScraper
from src.exceptions.scraping import ScrapingError

def test_create_selenium_scraper():
    """Test that the factory returns a SeleniumAfishaScraper for 'selenium' type."""
    config = {
        'base_url': 'http://example.com',
        'user_agent': 'test-agent',
        'headless': True,
    }
    scraper = ScraperFactory.create_scraper('selenium', config)
    assert isinstance(scraper, SeleniumAfishaScraper)

def test_create_telegram_scraper():
    """Test that the factory returns a TelegramChannelScraper for 'telegram' type."""
    config = {
        'channels_file': 'some/file.json',
    }
    scraper = ScraperFactory.create_scraper('telegram', config)
    assert isinstance(scraper, TelegramChannelScraper)

def test_create_scraper_invalid_type():
    """Test that the factory raises a ScrapingError for an unknown scraper type."""
    with pytest.raises(ScrapingError, match="Unsupported scraper type: invalid_type"):
        ScraperFactory.create_scraper('invalid_type', {})