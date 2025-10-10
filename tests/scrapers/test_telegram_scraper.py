import pytest
import json
from pathlib import Path
from src.scrapers.telegram.web import TelegramChannelScraper

@pytest.mark.asyncio
async def test_telegram_scraper_default_url_format(tmp_path: Path):
    """
    Tests that the Telegram scraper correctly generates the default channel URL
    with the '/s/' path required for web scraping.
    """
    # 1. Create a dummy channels file
    channels_data = [{"name": "testchannel"}]
    channels_file = tmp_path / "channels.json"
    channels_file.write_text(json.dumps(channels_data))

    # 2. Initialize the scraper with the dummy file
    config = {'channels_file': str(channels_file)}
    scraper = TelegramChannelScraper(config)

    # 3. Get categories
    await scraper.initialize()
    categories = await scraper.get_categories()
    await scraper.cleanup()

    # 4. Assert the URL is in the correct format
    assert len(categories) == 1
    assert 'url' in categories[0]
    assert categories[0]['url'] == "https://t.me/s/testchannel"