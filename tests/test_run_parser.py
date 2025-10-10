import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from src.models.event import EventCreate
from run_parser import AfishaParserRunner

pytestmark = pytest.mark.asyncio

@pytest.fixture
def mock_db_connection_class():
    """Mocks the AsyncDatabaseConnection class."""
    with patch('run_parser.AsyncDatabaseConnection') as mock_class:
        mock_instance = mock_class.return_value
        mock_instance.connect = AsyncMock()
        mock_instance.disconnect = AsyncMock()
        mock_instance.database = MagicMock()
        mock_instance.database.command = AsyncMock()
        yield mock_class

@pytest.fixture
def mock_scraper_factory():
    """Mocks the ScraperFactory."""
    with patch('run_parser.ScraperFactory') as mock_factory:
        yield mock_factory

@pytest.fixture
def runner(test_config):
    """Fixture to create an instance of AfishaParserRunner."""
    with patch('run_parser.config', test_config), \
         patch('src.utils.logging.setup_logging'), \
         patch('src.utils.logging.get_logger') as mock_get_logger:
        mock_get_logger.return_value = MagicMock()
        runner = AfishaParserRunner()
        runner.logger = mock_get_logger.return_value
        return runner

async def test_initialize_success(runner, mock_db_connection_class):
    """Test successful initialization of the runner."""
    await runner.initialize()

    mock_db_instance = mock_db_connection_class.return_value
    mock_db_instance.connect.assert_awaited_once()
    mock_db_instance.database.command.assert_awaited_with("ping")
    assert runner.db_connection is not None

async def test_initialize_db_connection_failure(runner, mock_db_connection_class):
    """Test initialization failure when DB connection fails."""
    mock_db_instance = mock_db_connection_class.return_value
    mock_db_instance.connect.side_effect = Exception("DB connection error")

    with pytest.raises(Exception, match="DB connection error"):
        await runner.initialize()

async def test_save_events_to_db(runner, mock_db_connection_class):
    """Test saving new and updating existing events to the database."""
    await runner.initialize()

    db = runner.db_connection.database
    db.events = MagicMock()
    db.events.find_one = AsyncMock()
    db.events.insert_one = AsyncMock()
    db.events.update_one = AsyncMock()

    event1 = EventCreate(url="http://example.com/event1", title="Event 1", date_str="2024-01-01", category="test")
    event2 = EventCreate(url="http://example.com/event2", title="Event 2", date_str="2024-01-02", category="test")

    db.events.find_one.return_value = None
    result = await runner.save_events_to_db([event1, event2])

    assert result['new'] == 2
    assert result['updated'] == 0
    assert db.events.insert_one.call_count == 2

    db.events.find_one.side_effect = [{"url": "http://example.com/event1"}, None]
    db.events.insert_one.reset_mock()
    result = await runner.save_events_to_db([event1, event2])

    assert result['new'] == 1
    assert result['updated'] == 1
    db.events.update_one.assert_awaited_once()
    db.events.insert_one.assert_awaited_once()

async def test_save_events_to_db_empty_list(runner):
    """Test that saving an empty list of events does nothing."""
    result = await runner.save_events_to_db([])
    assert result == {'new': 0, 'updated': 0}

async def test_parse_categories(runner, mock_db_connection_class, mock_scraper_factory):
    """Test the main category parsing logic with a mocked scraper."""
    mock_scraper = AsyncMock()
    mock_scraper.get_categories.return_value = [{'title': 'Concerts', 'name': 'concerts', 'url': 'http://ya.ru/concerts'}]

    async def event_generator():
        for i in range(3):
            yield EventCreate(url=f"http://event.com/{i}", title=f"Event {i}", date_str="2024-01-01", category="concerts")

    mock_scraper.scrape_category = MagicMock(return_value=event_generator())
    mock_scraper_factory.create_scraper.return_value = mock_scraper

    await runner.initialize()
    runner.save_events_to_db = AsyncMock(return_value={'new': 3, 'updated': 0})

    success = await runner.parse_categories(max_categories=1, max_events_per_category=3)

    assert success is True
    mock_scraper.initialize.assert_awaited_once()
    mock_scraper.get_categories.assert_awaited_once()
    mock_scraper.scrape_category.assert_called_once()

    runner.save_events_to_db.assert_awaited_once()
    events_saved = runner.save_events_to_db.call_args[0][0]
    assert len(events_saved) == 3

    assert runner.stats['total_events'] == 3
    assert runner.stats['new_events'] == 3
    assert runner.stats['categories_processed'] == 1

async def test_parse_categories_no_categories_found(runner, mock_db_connection_class, mock_scraper_factory):
    """Test parsing when the scraper finds no categories."""
    mock_scraper = AsyncMock()
    mock_scraper.get_categories.return_value = []
    mock_scraper_factory.create_scraper.return_value = mock_scraper

    await runner.initialize()
    success = await runner.parse_categories()

    assert success is False
    mock_scraper.initialize.assert_awaited_once()
    mock_scraper.get_categories.assert_awaited_once()
    mock_scraper.scrape_category.assert_not_called()
    assert runner.stats['categories_processed'] == 0

async def test_cleanup(runner, mock_db_connection_class):
    """Test that cleanup methods are called."""
    await runner.initialize()
    runner.scraper = AsyncMock()

    with patch('run_parser.close_connection_pool', new_callable=AsyncMock) as mock_close_pool:
        await runner.cleanup()

        runner.scraper.cleanup.assert_awaited_once()
        runner.db_connection.disconnect.assert_awaited_once()
        mock_close_pool.assert_awaited_once()