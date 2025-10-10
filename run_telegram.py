#!/usr/bin/env python3
"""
A console-based runner for the Telegram channel scraper.

This script serves as a simple demonstration and testing tool for the
`TelegramChannelScraper`. It performs the following steps:
1. Initializes the Telegram scraper.
2. Loads a list of channels from the JSON file specified in the configuration
   (default: `configs/telegram/channels.json`, can be overridden by the
   `TELEGRAM_CHANNELS_FILE` environment variable).
3. Scrapes a limited number of recent messages from the first channel in the list.
4. Prints the extracted, structured event-like data for each message to the console.

This provides a quick way to verify that the Telegram scraper is working correctly
without needing to run the full application pipeline.

Usage:
  python run_telegram.py
"""

import asyncio
import sys
from pathlib import Path
import logging

# Add src to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT / 'src'))

from src.scrapers import ScraperFactory
from src.config import config
from src.utils.logging import setup_logging


async def main():
    """
    The main asynchronous routine for running the Telegram scraper demo.

    It orchestrates the process of scraper initialization, channel loading,
    scraping, and result printing.
    """
    setup_logging(level="INFO", json_logs=False)
    logger = logging.getLogger(__name__)

    logger.info("=" * 60)
    logger.info("🚀 Starting Telegram Channels Scraper")
    logger.info("=" * 60)

    # Build scraper config
    channels_file = str(config.telegram.channels_file)
    scraper_config = {
        'channels_file': channels_file,
        'browser_user_agent': config.browser.user_agent,
        'max_channels': 5,
        'max_messages_per_channel': 10,
    }

    logger.info("⚙️  Configuration:")
    logger.info(f"   Channels file: {channels_file}")
    logger.info(f"   Max channels: {scraper_config['max_channels']}")
    logger.info(f"   Max messages per channel: {scraper_config['max_messages_per_channel']}")

    scraper = None
    try:
        scraper = ScraperFactory.create_scraper('telegram', scraper_config)
        await scraper.initialize()

        logger.info("\n📂 Loading channel list...")
        categories = await scraper.get_categories()
        if not categories:
            logger.warning("⚠️  No channels found")
            return

        logger.info(f"✅ Channels found: {len(categories)}")
        for i, cat in enumerate(categories, 1):
            logger.info(f"   {i}. {cat.get('title', cat.get('name'))}")

        # Scrape first channel as a demo
        first = categories[0]
        logger.info(f"\n🔍 Scraping channel: {first.get('title', first.get('name'))}")
        events = []
        async for ev in scraper.scrape_category(first):
            events.append(ev)
            if len(events) >= 5:
                break

        logger.info(f"✅ Events found: {len(events)}")
        for i, event in enumerate(events, 1):
            logger.info(f"\n   Event {i}:")
            logger.info(f"      Title: {event.title}")
            logger.info(f"      URL: {event.url}")
            if event.date:
                logger.info(f"      Date: {event.date}")
            if event.price:
                logger.info(f"      Price: {event.price}")
            if event.image:
                logger.info(f"      Image: {event.image}")

        logger.info("\n" + "=" * 60)
        logger.info("✅ TELEGRAM SCRAPING COMPLETED SUCCESSFULLY")
        logger.info("=" * 60)

    except KeyboardInterrupt:
        logger.info("\n⚠️  Stopped by user")
    except Exception as e:
        logger.error(f"❌ Error: {e}", exc_info=True)
    finally:
        if scraper:
            await scraper.cleanup()


if __name__ == "__main__":
    asyncio.run(main())

