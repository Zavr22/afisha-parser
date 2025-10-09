"""Storage service for database operations."""

from typing import List, Dict, Any, Optional
from datetime import datetime

from ..database import AsyncDatabaseConnection
from ..models.event import Event
from ..models.session import ScrapingSession
from ..utils.logging import LoggerMixin
from ..exceptions.database_exceptions import DatabaseException


class StorageService(LoggerMixin):
    """Service for handling database storage operations."""
    
    def __init__(self):
        """Initialize the storage service."""
        self.db_connection: Optional[AsyncDatabaseConnection] = None
    
    async def initialize(self) -> None:
        """Initialize database connection."""
        try:
            self.db_connection = AsyncDatabaseConnection()
            await self.db_connection.connect()
            # Ensure required indexes exist
            await self._ensure_indexes()
            self.logger.info("Storage service initialized")
        except Exception as e:
            self.logger.error(f"Failed to initialize storage service: {e}")
            raise DatabaseException(f"Storage initialization failed: {e}")
    
    async def cleanup(self) -> None:
        """Clean up database connection."""
        if self.db_connection:
            await self.db_connection.disconnect()
            self.db_connection = None
    
    async def save_event(self, event: Event) -> bool:
        """
        Save a single event to database.
        
        Args:
            event: Event to save
            
        Returns:
            True if saved successfully
        """
        if not self.db_connection:
            await self.initialize()
        
        try:
            db = self.db_connection.database
            
            # Check if event already exists
            existing = await db.events.find_one({"url": event.url})
            if existing:
                # Update existing event
                await db.events.update_one(
                    {"url": event.url},
                    {"$set": event.dict(exclude={'_id'})}
                )
                return False  # Not a new event
            else:
                # Insert new event
                event_dict = event.dict()
                event_dict['created_at'] = datetime.utcnow()
                event_dict['updated_at'] = datetime.utcnow()
                await db.events.insert_one(event_dict)
                return True  # New event saved
                
        except Exception as e:
            self.logger.error(f"Failed to save event: {e}")
            raise DatabaseException(f"Event save failed: {e}")

    async def _ensure_indexes(self) -> None:
        """Create necessary database indexes if they do not exist."""
        try:
            db = self.db_connection.database
            # Unique index for URL to prevent duplicates
            await db.events.create_index("url", unique=True, name="unique_url")
            # Helpful secondary indexes
            await db.events.create_index("category", name="idx_category")
            await db.events.create_index("created_at", name="idx_created_at")
            self.logger.debug("Ensured DB indexes on events collection")
        except Exception as e:
            self.logger.error(f"Failed to ensure indexes: {e}")
            # Do not raise here to allow app to continue; duplicates still prevented at app layer
    
    async def save_events_batch(self, events: List[Event]) -> int:
        """
        Save multiple events to database.
        
        Args:
            events: List of events to save
            
        Returns:
            Number of new events saved
        """
        if not events:
            return 0
        
        if not self.db_connection:
            await self.initialize()
        
        try:
            new_events_count = 0
            db = self.db_connection.database
            
            # Get existing URLs to avoid duplicates
            urls = [event.url for event in events]
            existing_docs = await db.events.find(
                {"url": {"$in": urls}}, 
                {"url": 1}
            ).to_list(None)
            existing_urls = {doc["url"] for doc in existing_docs}
            
            # Prepare new events for insertion
            new_events = []
            from pymongo import UpdateOne
            update_operations = []
            
            for event in events:
                event_dict = event.dict()
                
                if event.url in existing_urls:
                    # Prepare update operation
                    update_operations.append(
                        UpdateOne(
                            {"url": event.url},
                            {"$set": {**event_dict, "updated_at": datetime.utcnow()}},
                            upsert=False,
                        )
                    )
                else:
                    # New event
                    event_dict['created_at'] = datetime.utcnow()
                    event_dict['updated_at'] = datetime.utcnow()
                    new_events.append(event_dict)
                    new_events_count += 1
            
            # Bulk insert new events
            if new_events:
                await db.events.insert_many(new_events)
                self.logger.info(f"Inserted {len(new_events)} new events")
            
            # Bulk update existing events
            if update_operations:
                await db.events.bulk_write(update_operations)
                self.logger.info(f"Updated {len(update_operations)} existing events")
            
            return new_events_count
            
        except Exception as e:
            self.logger.error(f"Failed to save events batch: {e}")
            raise DatabaseException(f"Batch save failed: {e}")
    
    async def get_event_count(self) -> int:
        """Get total number of events in database."""
        if not self.db_connection:
            await self.initialize()
        
        try:
            db = self.db_connection.database
            return await db.events.count_documents({})
        except Exception as e:
            self.logger.error(f"Failed to get event count: {e}")
            return 0
    
    async def get_categories_stats(self) -> Dict[str, int]:
        """Get event count by category."""
        if not self.db_connection:
            await self.initialize()
        
        try:
            db = self.db_connection.database
            pipeline = [
                {"$group": {"_id": "$category", "count": {"$sum": 1}}},
                {"$sort": {"count": -1}}
            ]
            
            results = await db.events.aggregate(pipeline).to_list(None)
            return {result["_id"]: result["count"] for result in results}
            
        except Exception as e:
            self.logger.error(f"Failed to get categories stats: {e}")
            return {}
    
    async def save_session(self, session: ScrapingSession) -> None:
        """Save scraping session to database."""
        if not self.db_connection:
            await self.initialize()
        
        try:
            db = self.db_connection.database
            await db.sessions.insert_one(session.dict())
            self.logger.debug(f"Saved session: {session.session_id}")
        except Exception as e:
            self.logger.error(f"Failed to save session: {e}")
            raise DatabaseException(f"Session save failed: {e}")
    
    async def update_session(self, session: ScrapingSession) -> None:
        """Update existing scraping session."""
        if not self.db_connection:
            await self.initialize()
        
        try:
            db = self.db_connection.database
            await db.sessions.update_one(
                {"session_id": session.session_id},
                {"$set": session.dict()}
            )
            self.logger.debug(f"Updated session: {session.session_id}")
        except Exception as e:
            self.logger.error(f"Failed to update session: {e}")
            raise DatabaseException(f"Session update failed: {e}")
    
    async def get_session(self, session_id: str) -> Optional[ScrapingSession]:
        """Get scraping session by ID."""
        if not self.db_connection:
            await self.initialize()
        
        try:
            db = self.db_connection.database
            session_data = await db.sessions.find_one({"session_id": session_id})
            return ScrapingSession(**session_data) if session_data else None
        except Exception as e:
            self.logger.error(f"Failed to get session: {e}")
            return None
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform storage health check."""
        try:
            if not self.db_connection:
                await self.initialize()
            
            # Test database connection
            db = self.db_connection.database
            await db.command("ping")
            
            # Get basic stats
            event_count = await self.get_event_count()
            
            return {
                "status": "healthy",
                "connection": "active",
                "event_count": event_count,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
