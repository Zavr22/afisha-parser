#!/usr/bin/env python3
"""
Initializes necessary MongoDB indexes for the Afisha parser application.

This script connects to the MongoDB database specified in the application's
configuration and creates several indexes on the `events` collection to improve
query performance and enforce data integrity.

Specifically, it creates:
- A unique index on the `url` field to prevent duplicate events.
- An index on the `category` field for faster category-based lookups.
- An index on the `created_at` field for efficient time-based queries.

This script is idempotent and can be run multiple times safely, as MongoDB
will only create the indexes if they do not already exist.

Usage:
  1. Make sure your virtual environment is activated:
     `source .venv/bin/activate`
  2. Run the script from the project root:
     `python utils/init_db_indexes.py`
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from database import AsyncDatabaseConnection, close_connection_pool
from utils.logging import setup_logging


async def main():
    """
    Connects to the database and ensures all required indexes are created.
    """
    setup_logging(level="INFO", json_logs=False)
    conn = AsyncDatabaseConnection()
    try:
        await conn.connect()
        db = conn.database
        # Indexes
        await db.events.create_index("url", unique=True, name="unique_url")
        await db.events.create_index("category", name="idx_category")
        await db.events.create_index("created_at", name="idx_created_at")
        print("✅ Indexes ensured: unique_url, idx_category, idx_created_at")
    finally:
        await conn.disconnect()
        await close_connection_pool()


if __name__ == '__main__':
    asyncio.run(main())

