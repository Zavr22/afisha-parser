#!/usr/bin/env python3
"""
Yandex Afisha Parser - Main Execution Script.

This script serves as the entry point for the Yandex Afisha parser.
It initializes the database and the Selenium-based scraper, orchestrates
the parsing process, saves the collected data, and provides a summary
of the operation. It is designed to be run directly from the command line.
"""

import logging
import sys
import time
import os
from pathlib import Path
from scraper import AfishaSeleniumParser
from database import Database
from config import config

# Determine the correct path for logs (works in both Docker and local setups)
if os.path.exists('/app/logs'):
    log_path = '/app/logs/parser.log'
else:
    # Local execution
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
    """
    Main function to run the Yandex Afisha parser.

    This function orchestrates the entire parsing process:
    1. Sets up the database connection.
    2. Initializes and starts the Selenium scraper.
    3. Triggers the event parsing process.
    4. Saves the parsed events to the database.
    5. Prints a detailed summary of the parsing results.
    6. Ensures that the browser and database connections are properly
       closed on exit or interruption.
    """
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

