#!/usr/bin/env python3
"""
A production-ready command-line launcher for the Yandex Afisha Parser.

This script serves as the main entry point for running the parser in a
headless, production-like environment. It handles initialization of all
necessary components (logging, database, scraper), orchestrates the parsing
process, and provides a final summary of the run.

It supports different modes of operation:
- `test`: A quick run with a small number of categories and events.
- `medium`: A more comprehensive run, scraping all categories but limiting the
  number of events per category.
- `full`: A complete run, scraping all available data without limits.

The script can also target different data sources (e.g., 'afisha', 'telegram')
via a command-line flag.

Usage:
  python run_parser.py [test|medium|full] [--source=afisha|telegram]
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional

# Add the 'src' directory to the Python path to allow for absolute imports
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT / 'src'))

from src.scrapers import ScraperFactory, AfishaScraper
from src.database import AsyncDatabaseConnection, close_connection_pool
from src.models.event import Event, EventCreate
from src.utils.logging import setup_logging, get_logger
from src.config import config



class AfishaParserRunner:
    """
    A class to manage and orchestrate the entire parsing process.

    This class encapsulates the state and logic for a single parser run,
    including initialization, execution, resource cleanup, and statistics
    tracking.
    """
    
    def __init__(self):
        """Initializes the runner with default state."""
        self.logger = None
        self.db_connection = None
        self.scraper = None
        self.start_time = None
        self.stats = {
            'total_events': 0,
            'new_events': 0,
            'updated_events': 0,
            'categories_processed': 0,
            'errors': 0
        }
    
    async def initialize(self):
        """Initializes all necessary components for a parser run."""
        # Set up logging
        setup_logging(level="INFO", json_logs=False)
        self.logger = get_logger(self.__class__.__name__)
        
        self.logger.info("=" * 60)
        self.logger.info("🚀 Initializing Yandex Afisha Parser")
        self.logger.info("=" * 60)
        
        # Connect to the database
        try:
            self.db_connection = AsyncDatabaseConnection()
            await self.db_connection.connect()
            self.logger.info("✅ MongoDB connection established")
            
            # Ping the database to ensure it's responsive
            await self.db_connection.database.command("ping")
            self.logger.info("✅ MongoDB is available and responding")
            
        except Exception as e:
            self.logger.error(f"❌ Failed to connect to MongoDB: {e}")
            self.logger.error("💡 Make sure MongoDB is running:")
            self.logger.error("   docker-compose up -d mongodb")
            raise
    
    async def save_events_to_db(self, events: List[EventCreate]) -> Dict[str, int]:
        """
        Saves a list of events to the database.

        This method handles both inserting new events and updating existing ones
        based on the event URL.

        Args:
            events: A list of `EventCreate` objects to save.

        Returns:
            A dictionary with the counts of 'new' and 'updated' events.
        """
        if not events:
            return {'new': 0, 'updated': 0}
        
        db = self.db_connection.database
        new_count = 0
        updated_count = 0
        
        for event in events:
            try:
                event_dict = event.dict()
                event_dict['created_at'] = datetime.utcnow()
                event_dict['updated_at'] = datetime.utcnow()
                
                # Check for existing event by URL
                existing = await db.events.find_one({"url": event.url})
                
                if existing:
                    # Update existing event
                    await db.events.update_one(
                        {"url": event.url},
                        {"$set": {**event_dict, "updated_at": datetime.utcnow()}}
                    )
                    updated_count += 1
                else:
                    # Insert new event
                    await db.events.insert_one(event_dict)
                    new_count += 1
                    
            except Exception as e:
                self.logger.warning(f"Failed to save event: {e}")
                self.stats['errors'] += 1
                continue
        
        return {'new': new_count, 'updated': updated_count}
    
    async def parse_categories(self, 
                               max_categories: Optional[int] = None,
                               max_events_per_category: Optional[int] = None,
                               source: str = 'afisha'):
        """
        The main orchestration logic for parsing categories and their events.

        Args:
            max_categories: An optional limit on the number of categories to process.
            max_events_per_category: An optional limit on the number of events
                                     to scrape from each category.
            source: The data source to use ('afisha' or 'telegram').

        Returns:
            True if the parsing process completed without critical errors, False otherwise.
        """
        self.start_time = datetime.now()
        
        # Configure the scraper based on the selected source
        if source == 'telegram':
            scraper_type = 'telegram'
            scraper_config = {
                'channels_file': str(config.telegram.channels_file),
                'browser_user_agent': config.browser.user_agent,
                'max_channels': max_categories or config.scraping.max_categories,
                'max_messages_per_channel': max_events_per_category or 50,
            }
            self.logger.info("⚙️  Source: Telegram (web)")
            self.logger.info(f"   Channels file: {scraper_config['channels_file']}")
            self.logger.info(f"   Max channels: {scraper_config['max_channels']}")
            self.logger.info(f"   Max messages per channel: {scraper_config['max_messages_per_channel']}")
        else:
            scraper_type = 'selenium'
            scraper_config = {
                'base_url': config.scraping.base_url,
                'user_agent': config.browser.user_agent,
                'headless': config.browser.headless,
                'max_categories': max_categories or config.scraping.max_categories,
                'parse_selections': False,  # Simplified for reliability
                'parse_event_details': False
            }
            self.logger.info("⚙️  Source: Afisha (Yandex)")
            self.logger.info(f"   URL: {str(scraper_config['base_url'])}")
            self.logger.info(f"   Headless: {scraper_config['headless']}")
            self.logger.info(f"   Max categories: {scraper_config['max_categories']}")
        
        try:
            # Create and initialize the scraper
            self.logger.info("\n🕷️  Creating scraper...")
            self.scraper = ScraperFactory.create_scraper(scraper_type, scraper_config)
            
            self.logger.info("🔌 Initializing scraper...")
            await self.scraper.initialize()
            self.logger.info("✅ Scraper is ready")
            
            # Get and process categories
            self.logger.info("\n📂 Getting category list...")
            categories = await self.scraper.get_categories()
            
            if not categories:
                self.logger.warning("⚠️  No categories found!")
                return False
            
            self.logger.info(f"✅ Found {len(categories)} categories")
            
            # Limit number of categories if specified
            if max_categories and len(categories) > max_categories:
                categories = categories[:max_categories]
                self.logger.info(f"📌 Limited to {max_categories} categories")
            
            # Parse each category
            for idx, category in enumerate(categories, 1):
                self.logger.info("")
                self.logger.info("=" * 60)
                self.logger.info(f"📁 Category {idx}/{len(categories)}: {category['title']}")
                self.logger.info("=" * 60)
                
                category_events = []
                event_count = 0
                
                try:
                    async for event in self.scraper.scrape_category(category):
                        event_count += 1
                        category_events.append(event)
                        
                        # Show progress every 5 events
                        if event_count % 5 == 0:
                            self.logger.info(f"   📊 Collected {event_count} events...")
                        
                        # Limit events per category if specified
                        if max_events_per_category and event_count >= max_events_per_category:
                            self.logger.info(f"   ⏸️  Reached limit of {max_events_per_category} events")
                            break
                    
                    # Save to DB
                    if category_events:
                        self.logger.info(f"\n💾 Saving {len(category_events)} events to DB...")
                        save_result = await self.save_events_to_db(category_events)
                        
                        self.stats['total_events'] += len(category_events)
                        self.stats['new_events'] += save_result['new']
                        self.stats['updated_events'] += save_result['updated']
                        
                        self.logger.info(f"✅ Saved: {save_result['new']} new, "
                                       f"{save_result['updated']} updated")
                    else:
                        self.logger.warning(f"⚠️  No events found in category {category['name']}")
                    
                    self.stats['categories_processed'] += 1
                    
                except Exception as e:
                    self.logger.error(f"❌ Error parsing category {category['name']}: {e}")
                    self.stats['errors'] += 1
                    continue
            
            return True
            
        except KeyboardInterrupt:
            self.logger.warning("\n⚠️  Parsing interrupted by user")
            return False
            
        except Exception as e:
            self.logger.error(f"\n❌ Critical error: {e}", exc_info=True)
            return False
    
    async def cleanup(self):
        """Cleans up all resources, such as scraper and database connections."""
        self.logger.info("\n🧹 Cleaning up resources...")
        
        try:
            if self.scraper:
                await self.scraper.cleanup()
                self.logger.info("✅ Scraper stopped")
        except Exception as e:
            self.logger.error(f"Error stopping scraper: {e}")
        
        try:
            if self.db_connection:
                await self.db_connection.disconnect()
                self.logger.info("✅ DB connection closed")
        except Exception as e:
            self.logger.error(f"Error closing DB connection: {e}")
        
        try:
            await close_connection_pool()
        except Exception as e:
            self.logger.error(f"Error closing connection pool: {e}")
    
    def print_summary(self):
        """Prints a final summary of the parsing run statistics."""
        if not self.start_time:
            return
        
        elapsed = (datetime.now() - self.start_time).total_seconds()
        
        self.logger.info("")
        self.logger.info("=" * 60)
        self.logger.info("📊 FINAL STATISTICS")
        self.logger.info("=" * 60)
        self.logger.info(f"⏱️  Execution time: {elapsed:.1f}s ({elapsed/60:.1f} min)")
        self.logger.info(f"📁 Categories processed: {self.stats['categories_processed']}")
        self.logger.info(f"📋 Total events found: {self.stats['total_events']}")
        self.logger.info(f"✨ New events: {self.stats['new_events']}")
        self.logger.info(f"🔄 Updated events: {self.stats['updated_events']}")
        
        if self.stats['errors'] > 0:
            self.logger.info(f"⚠️  Errors: {self.stats['errors']}")
        
        if elapsed > 0 and self.stats['total_events'] > 0:
            rate = self.stats['total_events'] / elapsed
            self.logger.info(f"📈 Speed: {rate:.2f} events/sec")
        
        self.logger.info("=" * 60)


async def run_parser(max_categories: Optional[int] = None, 
                     max_events: Optional[int] = None,
                     source: str = 'afisha'):
    """
    The main async function that creates and runs the parser.

    Args:
        max_categories: Optional limit on the number of categories.
        max_events: Optional limit on the number of events per category.
        source: The data source to use.
    """
    runner = AfishaParserRunner()
    
    try:
        # Initialization
        await runner.initialize()
        
        # Parsing
        success = await runner.parse_categories(
            max_categories=max_categories,
            max_events_per_category=max_events,
            source=source,
        )
        
        return success
        
    finally:
        # Cleanup is always executed
        await runner.cleanup()
        runner.print_summary()


def main():
    """
    The main entry point of the script.

    Parses command-line arguments to determine the run mode and source, then
    starts the asyncio event loop to run the parser.
    """
    print("\n⚙️ Run Mode:")
    print("   1. Quick Test (2 categories, 10 events each)")
    print("   2. Medium (all categories, 50 events each)")
    print("   3. Full (all categories, all events)")
    print()
    
    # Simple command-line argument parsing
    max_categories = None
    max_events = None
    source = 'afisha'  # afisha|telegram
    
    # Parse arguments: [mode] [--source=afisha|telegram]
    args = sys.argv[1:]
    mode = args[0] if args else None
    if mode:
        if mode == "test" or mode == "1":
            max_categories = 2
            max_events = 10
            print("🧪 Mode: TEST")
        elif mode == "medium" or mode == "2":
            max_categories = None  # all
            max_events = 50
            print("📊 Mode: MEDIUM")
        elif mode == "full" or mode == "3":
            max_categories = None
            max_events = None
            print("🚀 Mode: FULL")
        else:
            # Could be the --source flag without a mode
            mode = None
            args = sys.argv[1:]
    else:
        # Default to test mode
        max_categories = 2
        max_events = 10
        print("🧪 Mode: TEST (default)")
        print("💡 Usage: python run_parser.py [test|medium|full] [--source=afisha|telegram]")

    # Handle --source=telegram flag
    for arg in args[1:] if mode else args:
        if arg.startswith("--source="):
            val = arg.split("=", 1)[1].strip().lower()
            if val in ("afisha", "telegram"):
                source = val
            else:
                print(f"❌ Unknown source: {val}")
                print("   Valid sources: afisha, telegram")
                sys.exit(1)
    
    print()
    print("=" * 60)
    print("⏳ Starting parser...")
    print("=" * 60)
    
    try:
        success = asyncio.run(run_parser(
            max_categories=max_categories,
            max_events=max_events,
            source=source,
        ))
        
        if success:
            print("\n" + "=" * 60)
            print("🎉 PARSING COMPLETED SUCCESSFULLY!")
            print("=" * 60)
            print("\n📊 To view data:")
            print("   python utils/view_data.py           - Interactive viewer")
            print("   python utils/quick_stats.py         - Quick stats")
            print("\n🔍 To search:")
            print("   python utils/view_data.py search 'theatre'")
            print("\n📈 For category stats:")
            print("   python utils/view_data.py categories")
        else:
            print("\n" + "=" * 60)
            print("❌ PARSING FINISHED WITH ERRORS")
            print("=" * 60)
            print("\n💡 Check the following:")
            print("   1. Is MongoDB running? (docker-compose up -d mongodb)")
            print("   2. Are dependencies installed? (pip install -r requirements.txt)")
            print("   3. Review the logs above for detailed error messages.")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n\n" + "=" * 60)
        print("👋 Parsing interrupted by user.")
        print("=" * 60)
        sys.exit(0)
        
    except Exception as e:
        print("\n\n" + "=" * 60)
        print(f"💥 CRITICAL ERROR: {e}")
        print("=" * 60)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
