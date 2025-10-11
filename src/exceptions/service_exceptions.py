"""Service-related exceptions."""

from typing import Optional, Dict, Any


class ServiceException(Exception):
    """
    Base exception for all service layer errors.

    This exception is intended to be subclassed for more specific service-level
    errors.

    Attributes:
        message: The error message.
        service: The name of the service where the error occurred.
        context: A dictionary containing extra context about the error.
    """
    
    def __init__(self, message: str, service: Optional[str] = None, 
                 context: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.service = service
        self.context = context or {}


class ConfigurationException(ServiceException):
    """
    Raised when there is an error with service configuration.

    This can happen if a required configuration key is missing or a value is
    invalid.

    Attributes:
        config_key: The configuration key that caused the error.
        config_value: The value associated with the problematic key.
    """
    
    def __init__(self, message: str, config_key: Optional[str] = None, 
                 config_value: Optional[Any] = None):
        super().__init__(message, "configuration")
        self.config_key = config_key
        self.config_value = config_value


class RateLimitException(ServiceException):
    """
    Raised when an operation is blocked due to rate limiting.

    This indicates that too many requests have been made in a given amount of time.

    Attributes:
        retry_after: The number of seconds to wait before retrying the operation.
    """
    
    def __init__(self, message: str = "Rate limit exceeded", 
                 retry_after: Optional[float] = None, service: Optional[str] = None):
        super().__init__(message, service)
        self.retry_after = retry_after