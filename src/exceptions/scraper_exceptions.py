"""Scraper-related exceptions."""

from typing import Optional


class ScraperException(Exception):
    """
    Base exception for all scraper-related errors.

    Attributes:
        message: The error message.
        url: The URL that was being processed when the error occurred.
        cause: The original exception that triggered this one.
    """
    
    def __init__(self, message: str, url: Optional[str] = None, cause: Optional[Exception] = None):
        super().__init__(message)
        self.url = url
        self.cause = cause


class CaptchaException(ScraperException):
    """
    Raised when a CAPTCHA is detected on a page and cannot be solved automatically.

    This exception signals that manual intervention or a different strategy is
    required to proceed with scraping.
    """
    
    def __init__(self, message: str = "CAPTCHA detected", url: Optional[str] = None):
        super().__init__(message, url)


class NavigationException(ScraperException):
    """
    Raised when the scraper fails to navigate to a specific URL.

    This can occur due to network issues, DNS problems, or HTTP errors like 404 or 500.

    Attributes:
        status_code: The HTTP status code received, if any.
    """
    
    def __init__(self, message: str, url: Optional[str] = None, status_code: Optional[int] = None):
        super().__init__(message, url)
        self.status_code = status_code


class ParsingException(ScraperException):
    """
    Raised when an error occurs while parsing the content of a web page.

    This is a base class for more specific parsing errors, like an element
    not being found.

    Attributes:
        selector: The CSS selector or XPath used when the error occurred.
        element_type: A description of the element being sought (e.g., 'event link').
    """
    
    def __init__(self, message: str, selector: Optional[str] = None, 
                 url: Optional[str] = None, element_type: Optional[str] = None):
        super().__init__(message, url)
        self.selector = selector
        self.element_type = element_type


class ElementNotFoundException(ParsingException):
    """
    Raised when a required HTML element is not found on the page.

    This is a specific type of `ParsingException` that indicates the scraper's
    assumptions about the page structure are not met.
    """
    
    def __init__(self, selector: str, url: Optional[str] = None, element_type: str = "element"):
        message = f"Required {element_type} not found with selector: {selector}"
        super().__init__(message, selector, url, element_type)


class TimeoutException(ScraperException):
    """
    Raised when a web driver operation times out.

    This can happen when waiting for a page to load or for a specific element
    to become visible.

    Attributes:
        timeout_seconds: The duration of the timeout in seconds.
        operation: A description of the operation that timed out (e.g., 'page_load').
    """
    
    def __init__(self, message: str, timeout_seconds: Optional[int] = None, 
                 operation: Optional[str] = None, url: Optional[str] = None):
        super().__init__(message, url)
        self.timeout_seconds = timeout_seconds
        self.operation = operation