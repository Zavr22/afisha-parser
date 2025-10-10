"""Database-related exceptions."""

from typing import Optional, Any


class DatabaseException(Exception):
    """Base exception for all database-related errors.

    Attributes:
        message: A description of the error.
        operation: The database operation that failed (e.g., 'insert', 'find').
        collection: The name of the collection on which the operation failed.
        cause: The original exception that caused this error.
    """
    
    def __init__(self, message: str, operation: Optional[str] = None, 
                 collection: Optional[str] = None, cause: Optional[Exception] = None):
        """Initializes the DatabaseException.

        Args:
            message: A description of the error.
            operation: The database operation that failed.
            collection: The name of the collection involved.
            cause: The original exception.
        """
        super().__init__(message)
        self.operation = operation
        self.collection = collection
        self.cause = cause


class ConnectionException(DatabaseException):
    """Raised when a connection to the database cannot be established.

    Attributes:
        host: The database host that was targeted.
        port: The database port that was targeted.
    """
    
    def __init__(self, message: str = "Failed to connect to database", 
                 host: Optional[str] = None, port: Optional[int] = None):
        """Initializes the ConnectionException.

        Args:
            message: A description of the connection error.
            host: The database host.
            port: The database port.
        """
        super().__init__(message)
        self.host = host
        self.port = port


class DuplicateEventException(DatabaseException):
    """Raised when attempting to insert an event that already exists in the database.

    Attributes:
        url: The URL of the duplicate event.
        event_id: The unique identifier of the duplicate event, if available.
    """
    
    def __init__(self, url: str, event_id: Optional[str] = None):
        """Initializes the DuplicateEventException.

        Args:
            url: The URL of the duplicate event.
            event_id: The ID of the duplicate event.
        """
        message = f"Event already exists with URL: {url}"
        super().__init__(message, "insert", "events")
        self.url = url
        self.event_id = event_id


class ValidationException(DatabaseException):
    """Raised when data validation fails before a database operation.

    This typically occurs when data does not conform to the expected schema.

    Attributes:
        field: The name of the field that failed validation.
        value: The value that caused the validation to fail.
        model: The name of the model or schema being validated.
    """
    
    def __init__(self, message: str, field: Optional[str] = None, 
                 value: Optional[Any] = None, model: Optional[str] = None):
        """Initializes the ValidationException.

        Args:
            message: A description of the validation error.
            field: The name of the invalid field.
            value: The value of the invalid field.
            model: The name of the model being validated.
        """
        super().__init__(message, "validation", model)
        self.field = field
        self.value = value
        self.model = model