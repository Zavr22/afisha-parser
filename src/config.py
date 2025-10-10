"""Configuration management using Pydantic Settings."""

from typing import Optional, List, Dict, Any
from pydantic import Field, field_validator, model_validator, HttpUrl
from pydantic_settings import BaseSettings
from pathlib import Path


class DatabaseConfig(BaseSettings):
    """
    Database configuration settings.

    Attributes:
        host: The database host.
        port: The database port.
        username: The username for database authentication.
        password: The password for database authentication.
        database: The name of the database to use.
        max_pool_size: The maximum number of connections in the connection pool.
        min_pool_size: The minimum number of connections in the connection pool.
        connect_timeout_ms: The connection timeout in milliseconds.
        server_selection_timeout_ms: The server selection timeout in milliseconds.
    """
    
    host: str = Field(default="localhost", env="MONGO_HOST")
    port: int = Field(default=27017, env="MONGO_PORT", ge=1, le=65535)
    username: str = Field(default="admin", env="MONGO_USERNAME")
    password: str = Field(default="password123", env="MONGO_PASSWORD")
    database: str = Field(default="afisha_db", env="MONGO_DB")
    
    # Connection settings
    max_pool_size: int = Field(default=10, env="MONGO_MAX_POOL_SIZE", ge=1, le=100)
    min_pool_size: int = Field(default=1, env="MONGO_MIN_POOL_SIZE", ge=0, le=50)
    connect_timeout_ms: int = Field(default=5000, env="MONGO_CONNECT_TIMEOUT_MS", ge=1000)
    server_selection_timeout_ms: int = Field(default=5000, env="MONGO_SERVER_SELECTION_TIMEOUT_MS", ge=1000)
    
    @property
    def uri(self) -> str:
        """
        Constructs the synchronous MongoDB connection URI.

        Returns:
            The MongoDB connection URI string.
        """
        return f"mongodb://{self.username}:{self.password}@{self.host}:{self.port}/"
    
    @property
    def async_uri(self) -> str:
        """
        Constructs the asynchronous MongoDB connection URI with pool size settings.

        Returns:
            The asynchronous MongoDB connection URI string.
        """
        return f"mongodb://{self.username}:{self.password}@{self.host}:{self.port}/?maxPoolSize={self.max_pool_size}&minPoolSize={self.min_pool_size}"
    
    class Config:
        env_prefix = "MONGO_"


class BrowserConfig(BaseSettings):
    """
    Browser configuration settings for Selenium.

    Attributes:
        headless: Whether to run the browser in headless mode.
        user_agent: The user agent string to use for the browser.
        window_width: The width of the browser window.
        window_height: The height of the browser window.
        page_load_timeout: The maximum time to wait for a page to load, in seconds.
        implicit_wait: The implicit wait time for Selenium, in seconds.
        disable_images: Whether to disable image loading in the browser.
        disable_javascript: Whether to disable JavaScript execution.
        enable_gpu: Whether to enable GPU acceleration.
    """
    
    headless: bool = Field(default=True, env="HEADLESS")
    user_agent: str = Field(
        default="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
        env="USER_AGENT"
    )
    window_width: int = Field(default=1920, env="WINDOW_WIDTH", ge=800, le=4000)
    window_height: int = Field(default=1080, env="WINDOW_HEIGHT", ge=600, le=3000)
    page_load_timeout: int = Field(default=60, env="PAGE_LOAD_TIMEOUT", ge=10, le=300)
    implicit_wait: int = Field(default=10, env="IMPLICIT_WAIT", ge=1, le=60)
    
    # Performance settings
    disable_images: bool = Field(default=False, env="DISABLE_IMAGES")
    disable_javascript: bool = Field(default=False, env="DISABLE_JAVASCRIPT")
    enable_gpu: bool = Field(default=False, env="ENABLE_GPU")
    
    @property
    def window_size(self) -> str:
        """
        Returns the window size as a string in 'width,height' format.

        Returns:
            A string representing the window dimensions.
        """
        return f"{self.window_width},{self.window_height}"
    
    class Config:
        env_prefix = "BROWSER_"


class ScrapingConfig(BaseSettings):
    """
    Configuration settings for the web scraping process.

    Attributes:
        base_url: The base URL for the Afisha website.
        min_delay_between_requests: The minimum delay in seconds between consecutive requests.
        max_delay_between_requests: The maximum delay in seconds between consecutive requests.
        min_delay_between_categories: The minimum delay in seconds between scraping different categories.
        max_delay_between_categories: The maximum delay in seconds between scraping different categories.
        max_categories: The maximum number of categories to scrape.
        max_selections_per_category: The maximum number of selections to scrape from each category.
        max_events_for_details: The maximum number of events to fetch detailed information for.
        max_events_per_page: The maximum number of events expected on a single page.
        parse_selections: A feature flag to enable or disable parsing of selections.
        parse_event_details: A feature flag to enable or disable parsing of event details.
        enable_screenshots: A feature flag to enable or disable taking screenshots on error.
        captcha_wait_timeout: The timeout in seconds to wait for manual CAPTCHA solving.
        captcha_check_interval: The interval in seconds to check if a CAPTCHA has been solved.
        max_captcha_attempts: The maximum number of attempts to solve a CAPTCHA.
        max_retries: The maximum number of retries for a failed request.
        retry_delay: The base delay in seconds for retries.
        exponential_backoff: Whether to use exponential backoff for retry delays.
    """
    
    base_url: HttpUrl = Field(default="https://afisha.yandex.ru/moscow", env="BASE_URL")
    
    # Rate limiting
    min_delay_between_requests: float = Field(default=1.0, env="MIN_DELAY", ge=0.1, le=10.0)
    max_delay_between_requests: float = Field(default=3.0, env="MAX_DELAY", ge=0.5, le=30.0)
    min_delay_between_categories: float = Field(default=8.0, env="MIN_CATEGORY_DELAY", ge=1.0, le=60.0)
    max_delay_between_categories: float = Field(default=15.0, env="MAX_CATEGORY_DELAY", ge=5.0, le=300.0)
    
    # Limits
    max_categories: Optional[int] = Field(default=6, env="MAX_CATEGORIES", ge=1, le=50)
    max_selections_per_category: Optional[int] = Field(default=6, env="MAX_SELECTIONS", ge=1, le=20)
    max_events_for_details: int = Field(default=10, env="MAX_EVENT_DETAILS", ge=1, le=100)
    max_events_per_page: int = Field(default=50, env="MAX_EVENTS_PER_PAGE", ge=10, le=200)
    
    # Feature flags
    parse_selections: bool = Field(default=True, env="PARSE_SELECTIONS")
    parse_event_details: bool = Field(default=True, env="PARSE_EVENT_DETAILS")
    enable_screenshots: bool = Field(default=True, env="ENABLE_SCREENSHOTS")
    
    # CAPTCHA handling
    captcha_wait_timeout: int = Field(default=120, env="CAPTCHA_TIMEOUT", ge=30, le=600)
    captcha_check_interval: int = Field(default=2, env="CAPTCHA_CHECK_INTERVAL", ge=1, le=10)
    max_captcha_attempts: int = Field(default=3, env="MAX_CAPTCHA_ATTEMPTS", ge=1, le=10)
    
    # Retry settings
    max_retries: int = Field(default=3, env="MAX_RETRIES", ge=1, le=10)
    retry_delay: float = Field(default=5.0, env="RETRY_DELAY", ge=1.0, le=30.0)
    exponential_backoff: bool = Field(default=True, env="EXPONENTIAL_BACKOFF")
    
    @model_validator(mode='after')
    def _validate_delay_ranges(self):
        """
        Validates that maximum delay values are greater than minimums.

        Raises:
            ValueError: If a max delay is not greater than its corresponding min delay.

        Returns:
            The validated model instance.
        """
        if self.max_delay_between_requests <= self.min_delay_between_requests:
            raise ValueError('max_delay_between_requests must be greater than min_delay_between_requests')
        if self.max_delay_between_categories <= self.min_delay_between_categories:
            raise ValueError('max_delay_between_categories must be greater than min_delay_between_categories')
        return self
    
    class Config:
        env_prefix = "SCRAPING_"


class LoggingConfig(BaseSettings):
    """
    Configuration for application logging.

    Attributes:
        level: The logging level (e.g., 'INFO', 'DEBUG').
        format: The format string for log messages.
        file_enabled: Whether to enable logging to a file.
        console_enabled: Whether to enable logging to the console.
        log_dir: The directory to store log files in.
        log_filename: The name of the log file.
        max_file_size: The maximum size of a log file in bytes before rotation.
        backup_count: The number of backup log files to keep.
        json_logs: Whether to format logs as JSON.
        include_stack_trace: Whether to include stack traces in JSON logs for errors.
    """
    
    level: str = Field(default="INFO", env="LOG_LEVEL")
    format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        env="LOG_FORMAT"
    )
    file_enabled: bool = Field(default=True, env="LOG_FILE_ENABLED")
    console_enabled: bool = Field(default=True, env="LOG_CONSOLE_ENABLED")
    
    # File logging
    log_dir: Path = Field(default=Path("logs"), env="LOG_DIR")
    log_filename: str = Field(default="parser.log", env="LOG_FILENAME")
    max_file_size: int = Field(default=10 * 1024 * 1024, env="LOG_MAX_FILE_SIZE", ge=1024)  # 10MB
    backup_count: int = Field(default=5, env="LOG_BACKUP_COUNT", ge=1, le=50)
    
    # Structured logging
    json_logs: bool = Field(default=False, env="JSON_LOGS")
    include_stack_trace: bool = Field(default=True, env="INCLUDE_STACK_TRACE")
    
    @field_validator('level')
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """
        Validates the provided log level string.

        Args:
            v: The log level string to validate.

        Raises:
            ValueError: If the log level is not a valid choice.

        Returns:
            The validated log level in uppercase.
        """
        valid_levels = {'DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'}
        if v.upper() not in valid_levels:
            raise ValueError(f'Invalid log level. Must be one of: {valid_levels}')
        return v.upper()
    
    @property
    def log_file_path(self) -> Path:
        """
        Constructs the full path to the log file.

        Returns:
            A Path object representing the full log file path.
        """
        return self.log_dir / self.log_filename
    
    class Config:
        env_prefix = "LOG_"


class Config(BaseSettings):
    """
    Main configuration class that aggregates all other configuration models.

    This class acts as the single source of truth for all application settings,
    loading values from environment variables and .env files.

    Attributes:
        environment: The application environment (e.g., 'development', 'production').
        debug: A flag to enable or disable debug mode.
        database: The database configuration.
        browser: The browser configuration.
        scraping: The web scraping configuration.
        logging: The logging configuration.
        telegram: The Telegram-specific configuration.
        app_name: The name of the application.
        version: The version of the application.
    """
    
    # Environment
    environment: str = Field(default="development", env="ENVIRONMENT")
    debug: bool = Field(default=False, env="DEBUG")
    
    # Sub-configurations
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    browser: BrowserConfig = Field(default_factory=BrowserConfig)
    scraping: ScrapingConfig = Field(default_factory=ScrapingConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    
    # Telegram settings
    class TelegramConfig(BaseSettings):
        """
        Configuration specific to the Telegram scraper.

        Attributes:
            channels_file: Path to the JSON file containing a list of channels to scrape.
            use_api: A flag to enable or disable using the Telegram API (future use).
            api_id: The Telegram API ID.
            api_hash: The Telegram API hash.
            bot_token: The token for a Telegram bot.
        """
        channels_file: Path = Field(default=Path("configs/telegram/channels.json"), env="TELEGRAM_CHANNELS_FILE")
        use_api: bool = Field(default=False, env="TELEGRAM_USE_API")
        api_id: Optional[int] = Field(default=None, env="TELEGRAM_API_ID")
        api_hash: Optional[str] = Field(default=None, env="TELEGRAM_API_HASH")
        bot_token: Optional[str] = Field(default=None, env="TELEGRAM_BOT_TOKEN")
        
        class Config:
            env_prefix = "TELEGRAM_"

    telegram: TelegramConfig = Field(default_factory=TelegramConfig)
    
    # Application settings
    app_name: str = Field(default="Yandex Afisha Parser", env="APP_NAME")
    version: str = Field(default="2.0.0", env="APP_VERSION")
    
    @field_validator('environment')
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """
        Validates the application environment string.

        Args:
            v: The environment string to validate.

        Raises:
            ValueError: If the environment is not a valid choice.

        Returns:
            The validated environment string in lowercase.
        """
        valid_envs = {'development', 'testing', 'staging', 'production'}
        if v.lower() not in valid_envs:
            raise ValueError(f'Invalid environment. Must be one of: {valid_envs}')
        return v.lower()
    
    @property
    def is_production(self) -> bool:
        """
        Checks if the current environment is 'production'.

        Returns:
            True if the environment is 'production', False otherwise.
        """
        return self.environment == "production"
    
    @property
    def is_development(self) -> bool:
        """
        Checks if the current environment is 'development'.

        Returns:
            True if the environment is 'development', False otherwise.
        """
        return self.environment == "development"
    
    def model_dump_safe(self) -> Dict[str, Any]:
        """
        Dumps the configuration to a dictionary, removing sensitive data.

        This method is useful for logging or displaying configuration without
        exposing credentials.

        Returns:
            A dictionary representation of the configuration with sensitive
            fields removed.
        """
        data = self.dict()
        # Remove sensitive fields
        if 'database' in data:
            data['database'].pop('password', None)
        return data
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"  # Ignore extra fields from .env


# Global configuration instance
config = Config()
