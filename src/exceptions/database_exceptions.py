"""Database-related exceptions."""

from typing import Optional, Any


class DatabaseException(Exception):
    """Base exception for database-related errors."""
    
    def __init__(self, message: str, operation: Optional[str] = None, 
                 collection: Optional[str] = None, cause: Optional[Exception] = None):
        super().__init__(message)
        self.operation = operation
        self.collection = collection
        self.cause = cause


class ConnectionException(DatabaseException):
    """Raised when database connection fails."""
    
    def __init__(self, message: str = "Failed to connect to database", 
                 host: Optional[str] = None, port: Optional[int] = None):
        super().__init__(message)
        self.host = host
        self.port = port


class DuplicateEventException(DatabaseException):
    """Raised when attempting to insert a duplicate event."""
    
    def __init__(self, url: str, event_id: Optional[str] = None):
        message = f"Event already exists with URL: {url}"
        super().__init__(message, "insert", "events")
        self.url = url
        self.event_id = event_id


class ValidationException(DatabaseException):
    """Raised when data validation fails before database operations."""
    
    def __init__(self, message: str, field: Optional[str] = None, 
                 value: Optional[Any] = None, model: Optional[str] = None):
        super().__init__(message, "validation", model)
        self.field = field
        self.value = value
        self.model = model