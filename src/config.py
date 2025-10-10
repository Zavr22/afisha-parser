import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """
    Configuration class for the Yandex Afisha parser.

    Loads settings from environment variables with sensible defaults.
    """
    # MongoDB settings
    MONGO_HOST: str = os.getenv('MONGO_HOST', 'localhost')
    """MongoDB host."""
    MONGO_PORT: int = int(os.getenv('MONGO_PORT', 27017))
    """MongoDB port."""
    MONGO_USERNAME: str = os.getenv('MONGO_USERNAME', 'admin')
    """MongoDB username."""
    MONGO_PASSWORD: str = os.getenv('MONGO_PASSWORD', 'password123')
    """MongoDB password."""
    MONGO_DB: str = os.getenv('MONGO_DB', 'afisha_db')
    """MongoDB database name."""
    
    # Scraper settings
    HEADLESS: bool = os.getenv('HEADLESS', 'true').lower() == 'true'
    """Run the browser in headless mode (without a GUI)."""
    BASE_URL: str = 'https://afisha.yandex.ru/moscow'
    """Base URL for Yandex Afisha."""
    
    # Browser settings
    USER_AGENT: str = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'
    """User agent string to mimic a real browser."""
    VIEWPORT: dict = {'width': 1920, 'height': 1080}
    """Browser viewport size."""
    
    # Delays (in milliseconds)
    PAGE_LOAD_TIMEOUT: int = 60000
    """Maximum time to wait for a page to load."""
    WAIT_AFTER_LOAD: int = 2000
    """Static delay after a page has loaded."""
    SCROLL_DELAY: int = 800
    """Delay between scroll actions."""
    
    # Delays between categories (seconds)
    MIN_DELAY_BETWEEN_CATEGORIES: int = 8
    """Minimum random delay between parsing different categories."""
    MAX_DELAY_BETWEEN_CATEGORIES: int = 15
    """Maximum random delay between parsing different categories."""
    
    # CAPTCHA wait timeout (seconds)
    CAPTCHA_WAIT_TIMEOUT: int = int(os.getenv('CAPTCHA_WAIT_TIMEOUT', 120))
    """Maximum time to wait for manual CAPTCHA solving."""
    
    # Categories to parse
    MAX_CATEGORIES: int = 6
    """Maximum number of categories to parse. Set to None to parse all."""
    
    # Selections (subcategories)
    PARSE_SELECTIONS: bool = True
    """Whether to parse subcategories (e.g., 'In Theaters Today')."""
    MAX_SELECTIONS_PER_CATEGORY: int = 6
    """Maximum number of subcategories to parse per main category."""
    
    # Event details
    PARSE_EVENT_DETAILS: bool = True
    """Whether to parse detailed information from individual event pages (slower)."""
    MAX_EVENTS_FOR_DETAILS: int = 10
    """Maximum number of events per category for which to parse detailed info."""
    
    @property
    def mongo_uri(self) -> str:
        """
        Constructs the MongoDB connection URI from individual settings.

        Returns:
            str: The full MongoDB connection URI.
        """
        return f"mongodb://{self.MONGO_USERNAME}:{self.MONGO_PASSWORD}@{self.MONGO_HOST}:{self.MONGO_PORT}/"

config = Config()

