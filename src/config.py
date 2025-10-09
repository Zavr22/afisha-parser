"""Configuration management using Pydantic Settings."""

from typing import Optional, List, Dict, Any
from pydantic import Field, field_validator, model_validator, HttpUrl
from pydantic_settings import BaseSettings
from pathlib import Path


class DatabaseConfig(BaseSettings):
    """Database configuration settings."""
    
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
        """Construct MongoDB URI."""
        return f"mongodb://{self.username}:{self.password}@{self.host}:{self.port}/"
    
    @property
    def async_uri(self) -> str:
        """Construct async MongoDB URI."""
        return f"mongodb://{self.username}:{self.password}@{self.host}:{self.port}/?maxPoolSize={self.max_pool_size}&minPoolSize={self.min_pool_size}"
    
    class Config:
        env_prefix = "MONGO_"


class BrowserConfig(BaseSettings):
    """Browser configuration settings."""
    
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
        """Get window size as string."""
        return f"{self.window_width},{self.window_height}"
    
    class Config:
        env_prefix = "BROWSER_"


class ScrapingConfig(BaseSettings):
    """Scraping behavior configuration."""
    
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
        """Ensure max delays are greater than min delays."""
        if self.max_delay_between_requests <= self.min_delay_between_requests:
            raise ValueError('max_delay_between_requests must be greater than min_delay_between_requests')
        if self.max_delay_between_categories <= self.min_delay_between_categories:
            raise ValueError('max_delay_between_categories must be greater than min_delay_between_categories')
        return self
    
    class Config:
        env_prefix = "SCRAPING_"


class LoggingConfig(BaseSettings):
    """Logging configuration."""
    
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
    def validate_log_level(cls, v):
        """Validate log level."""
        valid_levels = {'DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'}
        if v.upper() not in valid_levels:
            raise ValueError(f'Invalid log level. Must be one of: {valid_levels}')
        return v.upper()
    
    @property
    def log_file_path(self) -> Path:
        """Get full log file path."""
        return self.log_dir / self.log_filename
    
    class Config:
        env_prefix = "LOG_"


class Config(BaseSettings):
    """Main configuration class combining all settings."""
    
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
    def validate_environment(cls, v):
        """Validate environment."""
        valid_envs = {'development', 'testing', 'staging', 'production'}
        if v.lower() not in valid_envs:
            raise ValueError(f'Invalid environment. Must be one of: {valid_envs}')
        return v.lower()
    
    @property
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.environment == "production"
    
    @property
    def is_development(self) -> bool:
        """Check if running in development."""
        return self.environment == "development"
    
    def model_dump_safe(self) -> Dict[str, Any]:
        """Dump configuration without sensitive data."""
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
