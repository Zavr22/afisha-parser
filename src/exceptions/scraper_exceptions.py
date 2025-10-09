"""Scraper-related exceptions."""

from typing import Optional


class ScraperException(Exception):
    """Base exception for scraper-related errors."""
    
    def __init__(self, message: str, url: Optional[str] = None, cause: Optional[Exception] = None):
        super().__init__(message)
        self.url = url
        self.cause = cause


class CaptchaException(ScraperException):
    """Raised when CAPTCHA is detected and cannot be solved."""
    
    def __init__(self, message: str = "CAPTCHA detected", url: Optional[str] = None):
        super().__init__(message, url)


class NavigationException(ScraperException):
    """Raised when navigation to a page fails."""
    
    def __init__(self, message: str, url: Optional[str] = None, status_code: Optional[int] = None):
        super().__init__(message, url)
        self.status_code = status_code


class ParsingException(ScraperException):
    """Raised when parsing page content fails."""
    
    def __init__(self, message: str, selector: Optional[str] = None, 
                 url: Optional[str] = None, element_type: Optional[str] = None):
        super().__init__(message, url)
        self.selector = selector
        self.element_type = element_type


class ElementNotFoundException(ParsingException):
    """Raised when a required element is not found on the page."""
    
    def __init__(self, selector: str, url: Optional[str] = None, element_type: str = "element"):
        message = f"Required {element_type} not found with selector: {selector}"
        super().__init__(message, selector, url, element_type)


class TimeoutException(ScraperException):
    """Raised when an operation times out."""
    
    def __init__(self, message: str, timeout_seconds: Optional[int] = None, 
                 operation: Optional[str] = None, url: Optional[str] = None):
        super().__init__(message, url)
        self.timeout_seconds = timeout_seconds
        self.operation = operation