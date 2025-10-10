import pytest
from src.config import Config, DatabaseConfig

@pytest.fixture(scope="session")
def test_config():
    """Returns a Config instance for testing."""
    return Config(
        environment="testing",
        debug=True,
        database=DatabaseConfig(
            host="localhost",
            port=27017,
            username="testuser",
            password="testpassword",
            database="test_db",
        ),
    )