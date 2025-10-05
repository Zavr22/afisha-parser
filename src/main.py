#!/usr/bin/env python3
"""
Yandex Afisha Parser - Selenium Version
Uses undetected-chromedriver for better bot detection bypass
"""

import logging
import sys
import time
import os
from pathlib import Path
from scraper import AfishaSeleniumParser
from database import Database
from config import config

# Определить правильный путь к логам (работает и в Docker и локально)
if os.path.exists('/app/logs'):
    log_path = '/app/logs/parser.log'
else:
    # Локальный запуск
    log_dir = Path(__file__).parent.parent / 'logs'
    log_dir.mkdir(exist_ok=True)
    log_path = log_dir / 'parser.log'

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_path),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


def main():
    """Main function with Selenium parser"""
    logger.info("=" * 50)
    logger.info("Yandex Afisha Parser")
    logger.info("=" * 50)
    
    db = None
    parser = None
    
    try:
        # Initialize database
        logger.info("Connecting to database...")
        db = Database()
        logger.info(f"Current events in database: {db.count_events()}")
        
        # Initialize Selenium parser
        logger.info("Initializing parser...")
        parser = AfishaSeleniumParser(headless=config.HEADLESS)
        parser.start()
        
        # Parse all events
        logger.info("Starting to parse events...")
        start_time = time.time()
        
        events = parser.parse_all_events()
        
        if not events:
            logger.warning("No events were parsed!")
        else:
            # Save events to database
            logger.info(f"Saving {len(events)} events to database...")
            saved_count = db.save_events_batch(events)
            
            elapsed_time = time.time() - start_time
            
            # Print summary
            logger.info("=" * 50)
            logger.info("Parsing Summary")
            logger.info("=" * 50)
            logger.info(f"Total events found: {len(events)}")
            logger.info(f"New events saved: {saved_count}")
            logger.info(f"Duplicates skipped: {len(events) - saved_count}")
            logger.info(f"Total in database: {db.count_events()}")
            logger.info(f"Time elapsed: {elapsed_time:.2f}s")
            logger.info("=" * 50)
            
            # Events by category
            categories = set(event['category'] for event in events)
            for category in categories:
                count = db.count_events_by_category(category)
                logger.info(f"  {category}: {count} events")
        
    except KeyboardInterrupt:
        logger.info("Parser interrupted by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)
    finally:
        # Cleanup
        if parser:
            logger.info("Closing browser...")
            parser.close()
        
        if db:
            logger.info("Closing database...")
            db.close()
        
        logger.info("Parser finished")


if __name__ == '__main__':
    main()

