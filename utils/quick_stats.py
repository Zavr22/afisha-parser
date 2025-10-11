#!/usr/bin/env python3
"""
A utility script to display quick, high-level statistics about the data
in the MongoDB database.

This script provides a fast way to check the state of the database without
the overhead of a more complex tool. It connects to the database, retrieves
key metrics, prints them to the console, and then disconnects.

The statistics displayed include:
- Total number of events in the database.
- Number of unique categories found.
- Timestamp of the most recently scraped event.
- A breakdown of the top 5 categories by event count.

This is useful for a quick health check or to get a snapshot of the data
after a parsing run.

Usage:
  1. Make sure your virtual environment is activated:
     `source .venv/bin/activate`
  2. Run the script from the project root:
     `python utils/quick_stats.py`
"""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

try:
    from database import AsyncDatabaseConnection, close_connection_pool
except ImportError as e:
    print(f"❌ Import error: {e}")
    sys.exit(1)


async def quick_stats():
    """
    Connects to the database, fetches key statistics, and prints them.

    This function performs several aggregations to get a quick overview of the
    `events` collection, including total counts, category distribution, and the
    latest entry time. It handles its own database connection lifecycle.
    """
    db_conn = None
    try:
        db_conn = AsyncDatabaseConnection()
        await db_conn.connect()
        db = db_conn.database
        
        # Quick stats
        total = await db.events.count_documents({})
        print(f"📊 Total events: {total:,}")
        
        if total > 0:
            # Categories
            categories = await db.events.distinct("category")
            print(f"📂 Categories: {len(categories)}")
            
            # Latest event
            latest = await db.events.find().sort("created_at", -1).limit(1).to_list(1)
            if latest:
                latest_date = latest[0].get("created_at")
                if latest_date:
                    print(f"🕐 Latest: {latest_date.strftime('%Y-%m-%d %H:%M')}")
            
            # Category breakdown
            pipeline = [
                {"$group": {"_id": "$category", "count": {"$sum": 1}}},
                {"$sort": {"count": -1}},
                {"$limit": 5}
            ]
            top_cats = await db.events.aggregate(pipeline).to_list(5)
            
            print("🏷️  Top categories:")
            for cat in top_cats:
                print(f"   {cat['_id']}: {cat['count']:,}")
        
        else:
            print("⚠️  No data found. Run parser first!")
    
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        if db_conn:
            await db_conn.disconnect()
        await close_connection_pool()


if __name__ == '__main__':
    asyncio.run(quick_stats())
