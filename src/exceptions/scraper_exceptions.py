"""Scraper-related exceptions."""

from typing import Optional


class ScraperException(Exception):
    """Base exception for all scraper-related errors.

    Attributes:
        message: A description of the error.
        url: The URL that was being accessed when the error occurred.
        cause: The original exception that caused this error.
    """
    
    def __init__(self, message: str, url: Optional[str] = None, cause: Optional[Exception] = None):
        """Initializes the ScraperException.

        Args:
            message: A description of the error.
            url: The URL being accessed.
            cause: The original exception.
        """
        super().__init__(message)
        self.url = url
        self.cause = cause


class CaptchaException(ScraperException):
    """Raised when a CAPTCHA is detected on a page."""
    
    def __init__(self, message: str = "CAPTCHA detected", url: Optional[str] = None):
        """Initializes the CaptchaException.

        Args:
            message: A description of the CAPTCHA event.
            url: The URL where the CAPTCHA was detected.
        """
        super().__init__(message, url)


class NavigationException(ScraperException):
    """Raised when navigation to a URL fails, for instance, due to an HTTP error.

    Attributes:
        status_code: The HTTP status code of the failed navigation attempt, if available.
    """
    
    def __init__(self, message: str, url: Optional[str] = None, status_code: Optional[int] = None):
        """Initializes the NavigationException.

        Args:
            message: A description of the navigation failure.
            url: The URL that could not be reached.
            status_code: The HTTP status code, if available.
        """
        super().__init__(message, url)
        self.status_code = status_code


class ParsingException(ScraperException):
    """Raised when an error occurs during the parsing of page content.

    Attributes:
        selector: The CSS selector used when the parsing error occurred.
        element_type: A description of the type of element being parsed (e.g., 'event link').
    """
    
    def __init__(self, message: str, selector: Optional[str] = None, 
                 url: Optional[str] = None, element_type: Optional[str] = None):
        """Initializes the ParsingException.

        Args:
            message: A description of the parsing error.
            selector: The CSS selector that failed.
            url: The URL of the page being parsed.
            element_type: The type of element being sought.
        """
        super().__init__(message, url)
        self.selector = selector
        self.element_type = element_type


class ElementNotFoundException(ParsingException):
    """A subclass of ParsingException raised when a required element is not found on the page."""
    
    def __init__(self, selector: str, url: Optional[str] = None, element_type: str = "element"):
        """Initializes the ElementNotFoundException.

        Args:
            selector: The CSS selector for the missing element.
            url: The URL of the page where the element was not found.
            element_type: A description of the missing element.
        """
        message = f"Required {element_type} not found with selector: {selector}"
        super().__init__(message, selector, url, element_type)


class TimeoutException(ScraperException):
    """Raised when a time-sensitive operation exceeds its deadline.

    Attributes:
        timeout_seconds: The duration of the timeout in seconds.
        operation: A description of the operation that timed out.
    """
    
    def __init__(self, message: str, timeout_seconds: Optional[int] = None, 
                 operation: Optional[str] = None, url: Optional[str] = None):
        """Initializes the TimeoutException.

        Args:
            message: A description of the timeout event.
            timeout_seconds: The timeout duration in seconds.
            operation: The name or description of the timed-out operation.
            url: The URL at which the timeout occurred.
        """
        super().__init__(message, url)
        self.timeout_seconds = timeout_seconds
        self.operation = operation