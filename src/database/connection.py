"""Database connection management with connection pooling."""

from typing import Optional, Dict, Any, AsyncIterator
from contextlib import asynccontextmanager
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
import structlog

from ..config import config
from ..exceptions import ConnectionException
from ..utils import LoggerMixin


logger = structlog.get_logger(__name__)


class DatabaseConnection(LoggerMixin):
    """Synchronous database connection manager."""
    
    def __init__(self, uri: Optional[str] = None, database_name: Optional[str] = None):
        self.uri = uri or config.database.uri
        self.database_name = database_name or config.database.database
        self.client: Optional[MongoClient] = None
        self.database: Optional[Database] = None
        self._connected = False
    
    def connect(self) -> None:
        """Establish database connection."""
        try:
            self.logger.info("Connecting to MongoDB", uri=self.uri.replace(config.database.password, "****"))
            
            self.client = MongoClient(
                self.uri,
                serverSelectionTimeoutMS=config.database.server_selection_timeout_ms,
                connectTimeoutMS=config.database.connect_timeout_ms,
                maxPoolSize=config.database.max_pool_size,
                minPoolSize=config.database.min_pool_size,
            )
            
            # Test connection
            self.client.admin.command('ping')
            
            self.database = self.client[self.database_name]
            self._connected = True
            
            self.logger.info(
                "Successfully connected to MongoDB",
                database=self.database_name,
                max_pool_size=config.database.max_pool_size
            )
            
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            self.log_error(e)
            raise ConnectionException(
                f"Failed to connect to MongoDB: {str(e)}",
                host=config.database.host,
                port=config.database.port
            )
    
    def disconnect(self) -> None:
        """Close database connection."""
        if self.client:
            self.client.close()
            self._connected = False
            self.logger.info("Database connection closed")
    
    def is_connected(self) -> bool:
        """Check if connected to database."""
        return self._connected and self.client is not None
    
    def get_database(self) -> Database:
        """Get database instance."""
        if not self.is_connected():
            self.connect()
        return self.database
    
    def __enter__(self):
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()


class AsyncDatabaseConnection(LoggerMixin):
    """Asynchronous database connection manager with connection pooling."""
    
    def __init__(self, uri: Optional[str] = None, database_name: Optional[str] = None):
        self.uri = uri or config.database.async_uri
        self.database_name = database_name or config.database.database
        self.client: Optional[AsyncIOMotorClient] = None
        self.database: Optional[AsyncIOMotorDatabase] = None
        self._connected = False
        self._connection_lock = asyncio.Lock()
    
    async def connect(self) -> None:
        """Establish async database connection."""
        async with self._connection_lock:
            if self._connected:
                return
            
            try:
                self.logger.info("Connecting to MongoDB (async)", uri=self.uri.replace(config.database.password, "****"))
                
                self.client = AsyncIOMotorClient(
                    self.uri,
                    serverSelectionTimeoutMS=config.database.server_selection_timeout_ms,
                    connectTimeoutMS=config.database.connect_timeout_ms,
                )
                
                # Test connection
                await self.client.admin.command('ping')
                
                self.database = self.client[self.database_name]
                self._connected = True
                
                self.logger.info(
                    "Successfully connected to MongoDB (async)",
                    database=self.database_name
                )
                
            except (ConnectionFailure, ServerSelectionTimeoutError) as e:
                self.log_error(e)
                raise ConnectionException(
                    f"Failed to connect to MongoDB: {str(e)}",
                    host=config.database.host,
                    port=config.database.port
                )
    
    async def disconnect(self) -> None:
        """Close async database connection."""
        async with self._connection_lock:
            if self.client:
                self.client.close()
                self._connected = False
                self.logger.info("Async database connection closed")
    
    def is_connected(self) -> bool:
        """Check if connected to database."""
        return self._connected and self.client is not None
    
    async def get_database(self) -> AsyncIOMotorDatabase:
        """Get async database instance."""
        if not self.is_connected():
            await self.connect()
        return self.database
    
    async def __aenter__(self):
        await self.connect()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.disconnect()


class ConnectionPool:
    """Database connection pool manager."""
    
    def __init__(self, max_connections: int = 10):
        self.max_connections = max_connections
        self._connections: Dict[str, AsyncDatabaseConnection] = {}
        self._lock = asyncio.Lock()
        self.logger = structlog.get_logger(self.__class__.__name__)
    
    @asynccontextmanager
    async def get_connection(self, database_name: Optional[str] = None) -> AsyncIterator[AsyncDatabaseConnection]:
        """Get connection from pool."""
        db_name = database_name or config.database.database
        
        async with self._lock:
            if db_name not in self._connections:
                if len(self._connections) >= self.max_connections:
                    # Close least recently used connection
                    oldest_key = next(iter(self._connections))
                    await self._connections[oldest_key].disconnect()
                    del self._connections[oldest_key]
                
                # Create new connection
                conn = AsyncDatabaseConnection(database_name=db_name)
                await conn.connect()
                self._connections[db_name] = conn
                
                self.logger.debug(
                    "Created new database connection",
                    database=db_name,
                    pool_size=len(self._connections)
                )
        
        try:
            yield self._connections[db_name]
        except Exception as e:
            self.logger.error("Error using pooled connection", error=str(e))
            # Remove faulty connection
            async with self._lock:
                if db_name in self._connections:
                    await self._connections[db_name].disconnect()
                    del self._connections[db_name]
            raise
    
    async def close_all(self) -> None:
        """Close all connections in pool."""
        async with self._lock:
            for conn in self._connections.values():
                await conn.disconnect()
            self._connections.clear()
            self.logger.info("All database connections closed")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get connection pool statistics."""
        return {
            'active_connections': len(self._connections),
            'max_connections': self.max_connections,
            'databases': list(self._connections.keys())
        }


# Global connection pool
_connection_pool: Optional[ConnectionPool] = None


async def get_connection_pool() -> ConnectionPool:
    """Get global connection pool."""
    global _connection_pool
    if _connection_pool is None:
        _connection_pool = ConnectionPool(max_connections=config.database.max_pool_size)
    return _connection_pool


async def close_connection_pool() -> None:
    """Close global connection pool."""
    global _connection_pool
    if _connection_pool:
        await _connection_pool.close_all()
        _connection_pool = None