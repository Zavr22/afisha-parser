from pymongo import MongoClient, ASCENDING
from pymongo.errors import ConnectionFailure, DuplicateKeyError
from datetime import datetime
from typing import List, Dict, Optional
import logging
from config import config

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class Database:
    """
    Handles all interactions with the MongoDB database.

    This class provides methods to connect to the database, create indexes,
    save single or batch events, and retrieve event data.
    """
    def __init__(self):
        """
        Initializes the Database instance and establishes a connection.
        """
        self.client: Optional[MongoClient] = None
        self.db = None
        self.events_collection = None
        self.connect()
    
    def connect(self):
        """
        Connects to the MongoDB server using settings from the config.

        Raises:
            ConnectionFailure: If the connection to MongoDB fails.
        """
        try:
            self.client = MongoClient(
                config.mongo_uri,
                serverSelectionTimeoutMS=5000
            )
            # Test connection
            self.client.admin.command('ping')
            self.db = self.client[config.MONGO_DB]
            self.events_collection = self.db['events']
            self._create_indexes()
            logger.info(f"Successfully connected to MongoDB at {config.MONGO_HOST}")
        except ConnectionFailure as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise
    
    def _create_indexes(self):
        """
        Creates necessary indexes on the events collection for performance.

        Ensures a unique index on 'url' to prevent duplicate entries, and
        indexes on 'category' and 'date' for faster querying.
        """
        try:
            # Create unique index on event URL to prevent duplicates
            self.events_collection.create_index([('url', ASCENDING)], unique=True)
            # Create index on category for filtering
            self.events_collection.create_index([('category', ASCENDING)])
            # Create index on date
            self.events_collection.create_index([('date', ASCENDING)])
            logger.info("Database indexes created successfully")
        except Exception as e:
            logger.warning(f"Error creating indexes: {e}")
    
    def save_event(self, event_data: Dict) -> bool:
        """
        Saves a single event to the database.

        The event data is augmented with a `scraped_at` timestamp. If the
        event URL already exists, it is skipped.

        Args:
            event_data (Dict): A dictionary containing the event's data.

        Returns:
            bool: True if the event was saved successfully, False otherwise.
        """
        try:
            event_data['scraped_at'] = datetime.utcnow()
            self.events_collection.insert_one(event_data)
            logger.info(f"Saved event: {event_data.get('title', 'Unknown')}")
            return True
        except DuplicateKeyError:
            logger.debug(f"Duplicate event skipped: {event_data.get('url', 'Unknown')}")
            return False
        except Exception as e:
            logger.error(f"Error saving event: {e}")
            return False
    
    def save_events_batch(self, events: List[Dict]) -> int:
        """
        Saves a list of events to the database.

        Args:
            events (List[Dict]): A list of event data dictionaries.

        Returns:
            int: The number of events that were successfully saved.
        """
        saved_count = 0
        for event in events:
            if self.save_event(event):
                saved_count += 1
        return saved_count
    
    def get_event_by_url(self, url: str) -> Optional[Dict]:
        """
        Retrieves a single event from the database by its URL.

        Args:
            url (str): The URL of the event to retrieve.

        Returns:
            Optional[Dict]: The event data, or None if not found.
        """
        return self.events_collection.find_one({'url': url})
    
    def get_events_by_category(self, category: str) -> List[Dict]:
        """
        Retrieves all events belonging to a specific category.

        Args:
            category (str): The category name to filter by.

        Returns:
            List[Dict]: A list of events in the specified category.
        """
        return list(self.events_collection.find({'category': category}))
    
    def get_all_events(self) -> List[Dict]:
        """
        Retrieves all events from the database.

        Returns:
            List[Dict]: A list of all events.
        """
        return list(self.events_collection.find())
    
    def count_events(self) -> int:
        """
        Counts the total number of events in the database.

        Returns:
            int: The total event count.
        """
        return self.events_collection.count_documents({})
    
    def count_events_by_category(self, category: str) -> int:
        """
        Counts the number of events in a specific category.

        Args:
            category (str): The category name to count events for.

        Returns:
            int: The number of events in the category.
        """
        return self.events_collection.count_documents({'category': category})
    
    def delete_all_events(self) -> int:
        """
        Deletes all events from the database.

        Returns:
            int: The number of events deleted.
        """
        result = self.events_collection.delete_many({})
        logger.info(f"Deleted {result.deleted_count} events")
        return result.deleted_count
    
    def close(self):
        """
        Closes the connection to the MongoDB database.
        """
        if self.client:
            self.client.close()
            logger.info("Database connection closed")

