"""Service-related exceptions."""

from typing import Optional, Dict, Any


class ServiceException(Exception):
    """Base exception for service-related errors."""
    
    def __init__(self, message: str, service: Optional[str] = None, 
                 context: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.service = service
        self.context = context or {}


class ConfigurationException(ServiceException):
    """Raised when service configuration is invalid."""
    
    def __init__(self, message: str, config_key: Optional[str] = None, 
                 config_value: Optional[Any] = None):
        super().__init__(message, "configuration")
        self.config_key = config_key
        self.config_value = config_value


class RateLimitException(ServiceException):
    """Raised when rate limits are exceeded."""
    
    def __init__(self, message: str = "Rate limit exceeded", 
                 retry_after: Optional[float] = None, service: Optional[str] = None):
        super().__init__(message, service)
        self.retry_after = retry_after