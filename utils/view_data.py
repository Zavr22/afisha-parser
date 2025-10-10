#!/usr/bin/env python3
"""
An interactive command-line utility for viewing and querying data from the
Afisha parser's MongoDB database.

This tool allows developers and administrators to quickly inspect the parsed data,
view statistics, search for specific events, and get an overview of the data's
health and completeness.

It can be run in two ways:
1.  With command-line arguments for one-off queries (e.g., `python utils/view_data.py overview`).
2.  Without arguments to enter an interactive mode with a command prompt.

Available commands include:
- `overview`: Shows a high-level summary of the database.
- `events [limit] [category]`: Displays the latest events, with optional filtering.
- `search <query>`: Performs a text search across event titles, descriptions, and venues.
- `categories`: Shows a detailed breakdown of data completeness for each category.
- `help`: Displays a list of all commands and examples.
- `exit`: Quits the interactive viewer.
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

try:
    from config import config
    from database import AsyncDatabaseConnection, close_connection_pool
    from models import Event
    from utils.logging import setup_logging, get_logger
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("Make sure you're running from the project root directory")
    sys.exit(1)


class DataViewer:
    """
    Encapsulates the logic for connecting to the database and displaying data.

    This class provides methods for each of the viewer's commands, handling
    database queries and formatting the output for the console.
    """
    
    def __init__(self):
        """Initializes the DataViewer."""
        self.logger = get_logger(self.__class__.__name__)
        self.db_connection: Optional[AsyncDatabaseConnection] = None
    
    async def initialize(self) -> None:
        """
        Initializes the database connection.

        Raises:
            Exception: If the connection to the database fails.
        """
        try:
            self.db_connection = AsyncDatabaseConnection()
            await self.db_connection.connect()
            self.logger.info("Connected to database successfully")
        except Exception as e:
            self.logger.error(f"Failed to connect to database: {e}")
            raise
    
    async def cleanup(self) -> None:
        """Closes the database connection and cleans up resources."""
        if self.db_connection:
            await self.db_connection.disconnect()
        await close_connection_pool()
    
    def print_separator(self, char: str = "=", length: int = 60) -> None:
        """Prints a separator line to the console for UI formatting."""
        print(char * length)
    
    async def get_database_stats(self) -> Dict[str, Any]:
        """
        Fetches a comprehensive set of statistics from the database.

        This includes total event counts, category breakdowns, and recent activity.

        Returns:
            A dictionary containing various database statistics.
        """
        db = self.db_connection.database
        
        # Basic counts
        total_events = await db.events.count_documents({})
        total_categories = len(await db.events.distinct("category"))
        
        # Events by category
        pipeline = [
            {"$group": {"_id": "$category", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}}
        ]
        categories_stats = await db.events.aggregate(pipeline).to_list(None)
        
        # Recent activity
        recent_pipeline = [
            {"$match": {"created_at": {"$exists": True}}},
            {"$sort": {"created_at": -1}},
            {"$limit": 1}
        ]
        recent_result = await db.events.aggregate(recent_pipeline).to_list(1)
        last_scraped = recent_result[0]["created_at"] if recent_result else None
        
        # Events by date range
        date_pipeline = [
            {"$match": {"created_at": {"$exists": True}}},
            {
                "$group": {
                    "_id": {
                        "$dateToString": {
                            "format": "%Y-%m-%d",
                            "date": "$created_at"
                        }
                    },
                    "count": {"$sum": 1}
                }
            },
            {"$sort": {"_id": -1}},
            {"$limit": 7}
        ]
        daily_stats = await db.events.aggregate(date_pipeline).to_list(None)
        
        return {
            "total_events": total_events,
            "total_categories": total_categories,
            "categories_stats": categories_stats,
            "last_scraped": last_scraped,
            "daily_stats": daily_stats
        }
    
    async def display_overview(self) -> None:
        """Fetches and displays a formatted overview of the database statistics."""
        self.print_separator()
        print("🎭 Yandex Afisha - Data Viewer v2.0")
        self.print_separator()
        
        try:
            stats = await self.get_database_stats()
            
            print(f"\n📊 Database Overview:")
            print(f"   Total events: {stats['total_events']:,}")
            print(f"   Categories: {stats['total_categories']}")
            
            if stats['last_scraped']:
                last_scraped_str = stats['last_scraped'].strftime("%Y-%m-%d %H:%M:%S")
                print(f"   Last update: {last_scraped_str}")
            
            if stats['total_events'] == 0:
                print("\n⚠️  No events found. Run the parser first!")
                print("   Use: python src/main.py")
                return
            
            # Categories breakdown
            print(f"\n📂 Events by Category:")
            self.print_separator("-", 40)
            for cat_stat in stats['categories_stats']:
                category = cat_stat['_id'] or 'Unknown'
                count = cat_stat['count']
                percentage = (count / stats['total_events']) * 100
                print(f"   {category.ljust(20)}: {count:,} ({percentage:.1f}%)")
            
            # Daily activity
            if stats['daily_stats']:
                print(f"\n📅 Recent Activity (Last 7 days):")
                self.print_separator("-", 40)
                for day_stat in stats['daily_stats']:
                    date = day_stat['_id']
                    count = day_stat['count']
                    print(f"   {date}: {count:,} events")
            
        except Exception as e:
            self.logger.error(f"Error getting overview: {e}")
            print(f"❌ Error: {e}")
    
    async def display_sample_events(self, limit: int = 5, category: Optional[str] = None) -> None:
        """
        Displays a sample of the most recent events from the database.

        Args:
            limit: The maximum number of events to display.
            category: An optional category name to filter the events.
        """
        print(f"\n🎫 Sample Events (Latest {limit}):")
        self.print_separator("-", 60)
        
        try:
            db = self.db_connection.database
            
            # Build query
            query = {}
            if category:
                query["category"] = category
                print(f"   Filtered by category: {category}")
            
            # Get sample events
            cursor = db.events.find(query).sort("created_at", -1).limit(limit)
            events = await cursor.to_list(length=limit)
            
            if not events:
                print("   No events found matching criteria.")
                return
            
            for i, event in enumerate(events, 1):
                print(f"\n{i}. 📍 {event.get('title', 'No title')[:80]}")
                print(f"   🏷️  Category: {event.get('category', 'N/A')}")
                
                if event.get('date'):
                    print(f"   📅 Date: {event.get('date')}")
                
                if event.get('venue'):
                    print(f"   🏢 Venue: {event.get('venue')[:50]}")
                
                if event.get('price'):
                    print(f"   💰 Price: {event.get('price')}")
                
                if event.get('description'):
                    desc = event.get('description')[:100]
                    if len(event.get('description', '')) > 100:
                        desc += "..."
                    print(f"   📝 Description: {desc}")
                
                print(f"   🔗 URL: {event.get('url', 'N/A')}")
                
                if event.get('created_at'):
                    created = event['created_at'].strftime("%Y-%m-%d %H:%M")
                    print(f"   🕐 Scraped: {created}")
        
        except Exception as e:
            self.logger.error(f"Error displaying sample events: {e}")
            print(f"❌ Error: {e}")
    
    async def search_events(self, query: str, limit: int = 10) -> None:
        """
        Performs a case-insensitive text search for events.

        The search is conducted on the `title`, `description`, and `venue` fields.

        Args:
            query: The text string to search for.
            limit: The maximum number of results to return.
        """
        print(f"\n🔍 Search Results for: '{query}'")
        self.print_separator("-", 60)
        
        try:
            db = self.db_connection.database
            
            # Text search query
            search_query = {
                "$or": [
                    {"title": {"$regex": query, "$options": "i"}},
                    {"description": {"$regex": query, "$options": "i"}},
                    {"venue": {"$regex": query, "$options": "i"}}
                ]
            }
            
            cursor = db.events.find(search_query).limit(limit)
            events = await cursor.to_list(length=limit)
            
            if not events:
                print(f"   No events found matching '{query}'")
                return
            
            print(f"   Found {len(events)} events:")
            
            for i, event in enumerate(events, 1):
                print(f"\n{i}. {event.get('title', 'No title')}")
                print(f"   Category: {event.get('category', 'N/A')}")
                print(f"   URL: {event.get('url', 'N/A')}")
        
        except Exception as e:
            self.logger.error(f"Error searching events: {e}")
            print(f"❌ Error: {e}")
    
    async def display_categories(self) -> None:
        """
        Displays detailed statistics for each category.

        This includes the total event count, the timestamp of the latest event,
        and data completeness percentages for key fields like price and venue.
        """
        print(f"\n📂 Detailed Category Information:")
        self.print_separator("-", 60)
        
        try:
            db = self.db_connection.database
            
            # Get categories with detailed stats
            pipeline = [
                {
                    "$group": {
                        "_id": "$category",
                        "count": {"$sum": 1},
                        "latest_event": {"$max": "$created_at"},
                        "has_prices": {"$sum": {"$cond": [{"$ne": ["$price", None]}, 1, 0]}},
                        "has_venues": {"$sum": {"$cond": [{"$ne": ["$venue", None]}, 1, 0]}},
                        "has_descriptions": {"$sum": {"$cond": [{"$ne": ["$description", None]}, 1, 0]}}
                    }
                },
                {"$sort": {"count": -1}}
            ]
            
            categories = await db.events.aggregate(pipeline).to_list(None)
            
            for cat in categories:
                category = cat['_id'] or 'Unknown'
                count = cat['count']
                latest = cat['latest_event']
                has_prices = cat['has_prices']
                has_venues = cat['has_venues']
                has_descriptions = cat['has_descriptions']
                
                print(f"\n🏷️  {category.upper()}")
                print(f"   Events: {count:,}")
                
                if latest:
                    latest_str = latest.strftime("%Y-%m-%d")
                    print(f"   Latest: {latest_str}")
                
                print(f"   Data completeness:")
                print(f"     Prices: {has_prices}/{count} ({(has_prices/count)*100:.1f}%)")
                print(f"     Venues: {has_venues}/{count} ({(has_venues/count)*100:.1f}%)")
                print(f"     Descriptions: {has_descriptions}/{count} ({(has_descriptions/count)*100:.1f}%)")
        
        except Exception as e:
            self.logger.error(f"Error displaying categories: {e}")
            print(f"❌ Error: {e}")
    
    def display_help(self) -> None:
        """Prints a help message with all available commands and usage examples."""
        print(f"\n📚 Available Commands:")
        self.print_separator("-", 40)
        print("   overview                 - Show database overview")
        print("   events [limit] [category] - Show sample events")
        print("   search <query>           - Search events")
        print("   categories               - Show category details")
        print("   help                     - Show this help")
        print("   exit                     - Exit viewer")
        print(f"\n💡 Examples:")
        print("   events 10 cinema         - Show 10 latest cinema events")
        print("   search Пушкин            - Search for 'Пушкин'")
        
        print(f"\n🔧 Database Connection:")
        print("   To connect directly to MongoDB:")
        print("   docker exec -it afisha_mongodb mongosh -u admin -p password123")
        print("   > use afisha_db")
        print("   > db.events.find().pretty()")
    
    async def interactive_mode(self) -> None:
        """
        Runs the interactive command-line interface.

        This method starts a loop that reads user input, parses commands,
        and calls the appropriate display function.
        """
        print(f"\n🎯 Interactive Mode - Type 'help' for commands")
        
        while True:
            try:
                command = input("\n> ").strip().lower()
                
                if not command:
                    continue
                
                parts = command.split()
                cmd = parts[0]
                
                if cmd in ['exit', 'quit', 'q']:
                    print("👋 Goodbye!")
                    break
                
                elif cmd == 'overview':
                    await self.display_overview()
                
                elif cmd == 'events':
                    limit = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 5
                    category = parts[2] if len(parts) > 2 else None
                    await self.display_sample_events(limit, category)
                
                elif cmd == 'search':
                    if len(parts) < 2:
                        print("❌ Usage: search <query>")
                        continue
                    query = ' '.join(parts[1:])
                    await self.search_events(query)
                
                elif cmd == 'categories':
                    await self.display_categories()
                
                elif cmd == 'help':
                    self.display_help()
                
                else:
                    print(f"❌ Unknown command: {cmd}")
                    print("   Type 'help' for available commands")
            
            except KeyboardInterrupt:
                print("\n👋 Goodbye!")
                break
            except Exception as e:
                print(f"❌ Error: {e}")


async def main():
    """
    The main entry point for the script.

    It sets up logging, initializes the DataViewer, and either runs a single
    command based on system arguments or starts the interactive mode.
    """
    # Setup logging (minimal for viewer)
    setup_logging(level="WARNING", json_logs=False)
    
    viewer = DataViewer()
    
    try:
        await viewer.initialize()
        
        # Check if arguments provided for one-off command execution
        if len(sys.argv) > 1:
            command = sys.argv[1].lower()
            
            if command == 'overview':
                await viewer.display_overview()
            elif command == 'events':
                limit = int(sys.argv[2]) if len(sys.argv) > 2 else 5
                category = sys.argv[3] if len(sys.argv) > 3 else None
                await viewer.display_sample_events(limit, category)
            elif command == 'categories':
                await viewer.display_categories()
            elif command == 'search':
                if len(sys.argv) < 3:
                    print("❌ Usage: python utils/view_data.py search <query>")
                    return
                query = ' '.join(sys.argv[2:])
                await viewer.search_events(query)
            else:
                print(f"❌ Unknown command: {command}")
                print("Available: overview, events, categories, search")
        else:
            # If no arguments, enter interactive mode
            await viewer.display_overview()
            await viewer.interactive_mode()
    
    except KeyboardInterrupt:
        print("\n👋 Interrupted by user")
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        sys.exit(1)
    finally:
        await viewer.cleanup()


if __name__ == '__main__':
    asyncio.run(main())
