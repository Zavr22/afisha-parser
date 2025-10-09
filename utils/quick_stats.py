#!/usr/bin/env python3
"""
Quick database stats utility - minimal version for fast checks.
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
    """Display quick database statistics."""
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
