"""
Database Layer Package.

This package contains modules for managing database connections, including
connection pooling for asynchronous operations. It abstracts the underlying
database implementation (MongoDB with Motor) and provides easy-to-use
components for the rest of the application.

Exports:
    - DatabaseConnection: A synchronous database connection manager.
    - AsyncDatabaseConnection: An asynchronous database connection manager.
    - get_connection_pool: A function to retrieve the global async connection pool.
    - close_connection_pool: A function to close all connections in the global pool.
"""

from .connection import (
    DatabaseConnection,
    AsyncDatabaseConnection,
    get_connection_pool,
    close_connection_pool,
)

__all__ = [
    "DatabaseConnection",
    "AsyncDatabaseConnection",
    "get_connection_pool",
    "close_connection_pool",
]
