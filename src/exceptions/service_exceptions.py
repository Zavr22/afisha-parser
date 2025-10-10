"""Service-related exceptions."""

from typing import Optional, Dict, Any


class ServiceException(Exception):
    """Base exception for all service-layer errors.

    Attributes:
        message: A description of the error.
        service: The name of the service where the error occurred.
        context: A dictionary containing context-specific information about the error.
    """
    
    def __init__(self, message: str, service: Optional[str] = None, 
                 context: Optional[Dict[str, Any]] = None):
        """Initializes the ServiceException.

        Args:
            message: A description of the error.
            service: The name of the service.
            context: A dictionary with additional error context.
        """
        super().__init__(message)
        self.service = service
        self.context = context or {}


class ConfigurationException(ServiceException):
    """Raised when there is an error with the service's configuration.

    Attributes:
        config_key: The configuration key that is invalid or missing.
        config_value: The invalid value that was provided for the configuration key.
    """
    
    def __init__(self, message: str, config_key: Optional[str] = None, 
                 config_value: Optional[Any] = None):
        """Initializes the ConfigurationException.

        Args:
            message: A description of the configuration error.
            config_key: The configuration key at fault.
            config_value: The value associated with the key.
        """
        super().__init__(message, "configuration")
        self.config_key = config_key
        self.config_value = config_value


class RateLimitException(ServiceException):
    """Raised when an operation is denied due to rate limiting.

    Attributes:
        retry_after: The number of seconds to wait before retrying the operation.
    """
    
    def __init__(self, message: str = "Rate limit exceeded", 
                 retry_after: Optional[float] = None, service: Optional[str] = None):
        """Initializes the RateLimitException.

        Args:
            message: A description of the rate limit event.
            retry_after: The recommended delay in seconds before a retry.
            service: The service that imposed the rate limit.
        """
        super().__init__(message, service)
        self.retry_after = retry_after