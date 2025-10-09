#!/usr/bin/env python3
"""
Initialize MongoDB indexes for the Afisha parser.

Creates:
- events.url unique index
- events.category index
- events.created_at index

Usage:
  source .venv/bin/activate
  python utils/init_db_indexes.py
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from database import AsyncDatabaseConnection, close_connection_pool
from utils.logging import setup_logging


async def main():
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

