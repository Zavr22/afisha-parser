"""Database-related exceptions."""

from typing import Optional, Any


class DatabaseException(Exception):
    """
    Base exception for all database-related errors.

    This exception is meant to be subclassed for more specific database errors.

    Attributes:
        message: The error message.
        operation: The database operation that failed (e.g., 'insert', 'find').
        collection: The name of the collection involved in the error.
        cause: The original exception that caused this error, if any.
    """
    
    def __init__(self, message: str, operation: Optional[str] = None, 
                 collection: Optional[str] = None, cause: Optional[Exception] = None):
        super().__init__(message)
        self.operation = operation
        self.collection = collection
        self.cause = cause


class ConnectionException(DatabaseException):
    """
    Raised when a connection to the database cannot be established.

    Attributes:
        message: The error message.
        host: The database host that was targeted.
        port: The database port that was targeted.
    """
    
    def __init__(self, message: str = "Failed to connect to database", 
                 host: Optional[str] = None, port: Optional[int] = None):
        super().__init__(message)
        self.host = host
        self.port = port


class DuplicateEventException(DatabaseException):
    """
    Raised when an attempt is made to insert a duplicate event into the database.

    This typically happens when an event with the same unique identifier (like a URL)
    already exists.

    Attributes:
        url: The URL of the duplicate event.
        event_id: The existing ID of the duplicate event, if known.
    """
    
    def __init__(self, url: str, event_id: Optional[str] = None):
        message = f"Event already exists with URL: {url}"
        super().__init__(message, "insert", "events")
        self.url = url
        self.event_id = event_id


class ValidationException(DatabaseException):
    """
    Raised when data fails validation before a database operation.

    This is used to indicate that the data intended for the database does not
    conform to the required schema or constraints.

    Attributes:
        message: The validation error message.
        field: The name of the field that failed validation.
        value: The value of the field that failed validation.
        model: The name of the data model that was being validated.
    """
    
    def __init__(self, message: str, field: Optional[str] = None, 
                 value: Optional[Any] = None, model: Optional[str] = None):
        super().__init__(message, "validation", model)
        self.field = field
        self.value = value
        self.model = model