#!/usr/bin/env python3
"""A script to run the Yandex.Afisha scraper with a visible browser window.

This script is intended for debugging purposes, allowing the user to observe
the scraper's behavior in real-time. It runs the Selenium scraper in
non-headless mode.
"""

import asyncio
import sys
from pathlib import Path

# Добавляем src в path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT / 'src'))

from src.scrapers import ScraperFactory
from src.config import config
from src.utils.logging import setup_logging
import logging


async def main():
    """The main asynchronous function to run the scraper in visual mode."""
    # Set up logging
    setup_logging(config.logging.level, config.logging.log_dir)
    logger = logging.getLogger(__name__)
    
    logger.info("=" * 60)
    logger.info("🚀 Starting Yandex Afisha Parser (VISUAL MODE)")
    logger.info("=" * 60)
    
    # Scraper configuration
    base_url_str = 'https://afisha.yandex.ru/moscow'
    scraper_config = {
        'base_url': base_url_str,
        'user_agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'headless': False,  # 👀 VISIBLE BROWSER!
        'max_categories': 2,
        'parse_selections': False,
        'parse_event_details': False
    }
    
    logger.info(f"⚙️  Configuration:")
    logger.info(f"   URL: {base_url_str}")
    logger.info(f"   Headless: {scraper_config['headless']}")
    logger.info(f"   Max categories: {scraper_config['max_categories']}")
    
    scraper = None
    try:
        # Create scraper
        logger.info("\n🕷️  Creating scraper...")
        scraper = ScraperFactory.create_scraper('selenium', scraper_config)
        
        # Initialize browser
        logger.info("🔌 Starting Chrome (visible mode)...")
        await scraper.initialize()
        logger.info("✅ Browser is open! Check the browser window.")
        
        # Get categories
        logger.info("\n📂 Getting category list...")
        categories = await scraper.get_categories()
        
        if not categories:
            logger.warning("⚠️  No categories found")
            return
        
        logger.info(f"✅ Found categories: {len(categories)}")
        
        # Show categories
        for i, cat in enumerate(categories[:scraper_config['max_categories']], 1):
            logger.info(f"   {i}. {cat.get('name', 'Untitled')}")
        
        # Parse the first category as an example
        if categories:
            first_cat = categories[0]
            logger.info(f"\n🔍 Parsing first category: {first_cat.get('name', 'N/A')}")
            
            events = await scraper.get_events(
                category_url=first_cat.get('url'),
                max_events=5
            )
            
            logger.info(f"✅ Found events: {len(events)}")
            
            for i, event in enumerate(events, 1):
                logger.info(f"\n   Event {i}:")
                logger.info(f"      Title: {event.title}")
                logger.info(f"      URL: {event.url}")
                if event.date:
                    logger.info(f"      Date: {event.date}")
                if event.price:
                    logger.info(f"      Price: {event.price}")
                if getattr(event, 'image', None):
                    logger.info(f"      Image: {event.image}")
        
        logger.info("\n" + "=" * 60)
        logger.info("✅ PARSING COMPLETED SUCCESSFULLY")
        logger.info("=" * 60)
        
        # Give some time to observe the browser
        logger.info("\n⏳ The browser will remain open for 10 more seconds...")
        await asyncio.sleep(10)
        
    except KeyboardInterrupt:
        logger.info("\n⚠️  Stopped by user")
    except Exception as e:
        logger.error(f"❌ Error: {e}", exc_info=True)
    finally:
        if scraper:
            logger.info("🧹 Closing browser...")
            await scraper.cleanup()
            logger.info("✅ Browser closed")


if __name__ == "__main__":
    asyncio.run(main())
