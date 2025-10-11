import pytest
from pydantic import ValidationError
from pathlib import Path
from src.config import Config, DatabaseConfig, ScrapingConfig, BrowserConfig, LoggingConfig

def test_database_config_uri():
    """Test that the DatabaseConfig constructs the correct URI."""
    db_config = DatabaseConfig(
        username="user",
        password="password",
        host="host",
        port=1234
    )
    assert db_config.uri == "mongodb://user:password@host:1234/"

def test_database_config_async_uri():
    """Test that the DatabaseConfig constructs the correct async URI."""
    db_config = DatabaseConfig(
        username="user",
        password="password",
        host="host",
        port=1234,
        max_pool_size=50,
        min_pool_size=5,
    )
    expected_uri = "mongodb://user:password@host:1234/?maxPoolSize=50&minPoolSize=5"
    assert db_config.async_uri == expected_uri

def test_browser_config_window_size():
    """Test the window_size property of BrowserConfig."""
    browser_config = BrowserConfig(window_width=1280, window_height=720)
    assert browser_config.window_size == "1280,720"

def test_scraping_config_delay_validation():
    """Test that ScrapingConfig validates delay ranges correctly."""
    # Valid case
    ScrapingConfig(
        min_delay_between_requests=1,
        max_delay_between_requests=2,
        min_delay_between_categories=5,
        max_delay_between_categories=10,
    )

    # Invalid request delay
    with pytest.raises(ValidationError, match="max_delay_between_requests must be greater than min_delay_between_requests"):
        ScrapingConfig(
            min_delay_between_requests=2,
            max_delay_between_requests=1
        )

    # Invalid category delay
    with pytest.raises(ValidationError, match="max_delay_between_categories must be greater than min_delay_between_categories"):
        ScrapingConfig(
            min_delay_between_categories=10,
            max_delay_between_categories=5
        )

def test_logging_config_log_level_validation():
    """Test that LoggingConfig validates the log level."""
    # Valid levels
    for level in ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL', 'debug']:
        config = LoggingConfig(level=level)
        assert config.level == level.upper()

    # Invalid level
    with pytest.raises(ValidationError, match="Invalid log level"):
        LoggingConfig(level='INVALID_LEVEL')

def test_logging_config_log_file_path():
    """Test the log_file_path property of LoggingConfig."""
    log_config = LoggingConfig(log_dir="custom_logs", log_filename="app.log")
    assert log_config.log_file_path == Path("custom_logs/app.log")

def test_main_config_environment_validation():
    """Test the environment validation in the main Config class."""
    # Valid environments
    for env in ['development', 'testing', 'staging', 'production', 'DEVELOPMENT']:
        config = Config(environment=env)
        assert config.environment == env.lower()

    # Invalid environment
    with pytest.raises(ValidationError, match="Invalid environment"):
        Config(environment='invalid_env')

def test_main_config_is_production_property():
    """Test the is_production property."""
    assert Config(environment='production').is_production is True
    assert Config(environment='development').is_production is False

def test_main_config_is_development_property():
    """Test the is_development property."""
    assert Config(environment='development').is_development is True
    assert Config(environment='production').is_development is False

def test_main_config_model_dump_safe():
    """Test that model_dump_safe removes sensitive information."""
    config = Config(
        database=DatabaseConfig(password="supersecret")
    )
    safe_dict = config.model_dump_safe()
    assert "password" not in safe_dict["database"]
    assert "username" in safe_dict["database"] # Ensure other fields are present