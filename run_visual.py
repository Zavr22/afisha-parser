#!/usr/bin/env python3
"""
A script to run the Yandex Afisha scraper with a visible browser window.

This runner is specifically designed for debugging and visual inspection of the
scraping process. It launches the Selenium scraper in non-headless mode,
allowing the user to observe the browser's actions in real-time.

The script performs a limited scrape:
- It fetches a few categories.
- It scrapes a small number of events from the first category.
- It prints the results to the console.

This is useful for diagnosing issues with element selection, page navigation,
or CAPTCHA handling.

Usage:
  python run_visual.py
"""

import asyncio
import sys
from pathlib import Path

# Add src to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT / 'src'))

from src.scrapers import ScraperFactory
from src.config import config
from src.utils.logging import setup_logging
import logging


async def main():
    """
    The main asynchronous routine for running the visual scraper demo.

    It configures and launches the scraper in non-headless mode, performs a
    sample scrape, and prints the results.
    """
    # Setup logging
    setup_logging(config.logging.level, config.logging.log_dir)
    logger = logging.getLogger(__name__)
    
    logger.info("=" * 60)
    logger.info("🚀 Starting Yandex Afisha Parser (VISIBLE BROWSER)")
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
        logger.info("✅ Browser opened! Check the browser window.")
        
        # Get categories
        logger.info("\n📂 Getting category list...")
        categories = await scraper.get_categories()
        
        if not categories:
            logger.warning("⚠️  No categories found")
            return
        
        logger.info(f"✅ Categories found: {len(categories)}")
        
        # Show categories
        for i, cat in enumerate(categories[:scraper_config['max_categories']], 1):
            logger.info(f"   {i}. {cat.get('name', 'Untitled')}")
        
        # Parse the first category for demonstration
        if categories:
            first_cat = categories[0]
            logger.info(f"\n🔍 Parsing first category: {first_cat.get('name', 'N/A')}")
            
            events = await scraper.get_events(
                category_url=first_cat.get('url'),
                max_events=5
            )
            
            logger.info(f"✅ Events found: {len(events)}")
            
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
        
        # Give user time to see the final state of the browser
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
