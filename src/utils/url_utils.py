"""
A collection of utilities for URL validation, normalization, and manipulation.

This module provides functions to handle common URL-related tasks such as
making URLs absolute, cleaning them by removing tracking parameters, validating
their structure, and extracting specific parts like the domain or path components.
It also includes helpers specific to the structure of Yandex Afisha URLs.
"""

from typing import Optional
from urllib.parse import urlparse, urljoin, parse_qs, urlencode, urlunparse
import re


def normalize_url(url: str, base_url: Optional[str] = None) -> Optional[str]:
    """
    Normalizes and cleans a URL to a consistent, canonical format.

    This function performs several normalization steps:
    1. Makes relative URLs absolute using the `base_url`.
    2. Ensures the URL has a scheme (defaults to 'https').
    3. Converts the domain to lowercase and removes the 'www.' prefix.
    4. Removes common tracking parameters (e.g., utm_*, fbclid).
    5. Removes the URL fragment (`#...`).
    
    Args:
        url: The URL string to normalize.
        base_url: The base URL to resolve relative URLs. Required if `url` is relative.
        
    Returns:
        The normalized URL string, or None if the input is invalid.
    """
    if not url or not isinstance(url, str):
        return None
    
    url = url.strip()
    
    # Handle relative URLs
    if base_url and not url.startswith(('http://', 'https://')):
        url = urljoin(base_url, url)
    
    try:
        parsed = urlparse(url)
        
        # Ensure scheme is present
        if not parsed.scheme:
            if base_url:
                base_parsed = urlparse(base_url)
                parsed = parsed._replace(scheme=base_parsed.scheme)
            else:
                parsed = parsed._replace(scheme='https')
        
        # Normalize domain
        if parsed.netloc:
            netloc = parsed.netloc.lower()
            # Remove www. prefix if present
            if netloc.startswith('www.'):
                netloc = netloc[4:]
            parsed = parsed._replace(netloc=netloc)
        
        # Clean query parameters
        if parsed.query:
            query_params = parse_qs(parsed.query, keep_blank_values=False)
            # Remove tracking parameters
            tracking_params = {
                'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content',
                'gclid', 'fbclid', 'dclid', '_ga', '_gl', 'mc_cid', 'mc_eid'
            }
            filtered_params = {
                k: v for k, v in query_params.items() 
                if k not in tracking_params
            }
            query = urlencode(filtered_params, doseq=True)
            parsed = parsed._replace(query=query)
        
        # Remove fragment for consistency
        parsed = parsed._replace(fragment='')
        
        normalized = urlunparse(parsed)
        
        # Validate result
        if is_valid_url(normalized):
            return normalized
            
    except Exception:
        pass
    
    return None


def is_valid_url(url: str) -> bool:
    """
    Performs a basic validation to check if a string is a well-formed URL.

    Args:
        url: The URL string to validate.
        
    Returns:
        True if the URL has a valid scheme (http/https) and network location,
        False otherwise.
    """
    if not url or not isinstance(url, str):
        return False
    
    try:
        parsed = urlparse(url)
        return all([
            parsed.scheme in ('http', 'https'),
            parsed.netloc,
            '.' in parsed.netloc,  # Must have domain
            not parsed.netloc.startswith('.'),  # Can't start with dot
            not parsed.netloc.endswith('.'),   # Can't end with dot
        ])
    except Exception:
        return False


def extract_domain(url: str) -> Optional[str]:
    """
    Extracts the domain name from a URL.

    This function removes the scheme, path, query, fragment, 'www.' prefix,
    and port number, returning only the core domain.
    
    Args:
        url: The URL to extract the domain from.
        
    Returns:
        The domain string (e.g., 'example.com') or None if the URL is invalid.
    """
    if not url:
        return None
    
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        
        # Remove www. prefix
        if domain.startswith('www.'):
            domain = domain[4:]
        
        # Remove port if present
        if ':' in domain:
            domain = domain.split(':')[0]
        
        return domain if domain else None
        
    except Exception:
        return None


def is_same_domain(url1: str, url2: str) -> bool:
    """
    Checks if two URLs belong to the same domain.
    
    Args:
        url1: The first URL.
        url2: The second URL.
        
    Returns:
        True if both URLs have the same domain, False otherwise.
    """
    domain1 = extract_domain(url1)
    domain2 = extract_domain(url2)
    
    return domain1 is not None and domain1 == domain2


def build_url(base_url: str, path: str, **params) -> str:
    """
    Constructs a full URL from a base URL, a path, and query parameters.

    This helper handles joining the base and path correctly and encodes the
    provided parameters into a query string.
    
    Args:
        base_url: The base URL (e.g., 'https://example.com').
        path: The URL path (e.g., '/search').
        **params: Keyword arguments to be used as query parameters.
                  Parameters with a value of `None` will be excluded.
        
    Returns:
        The complete, constructed URL string.
    """
    # Ensure base_url doesn't end with slash and path starts with slash
    base_url = base_url.rstrip('/')
    if not path.startswith('/'):
        path = '/' + path
    
    url = base_url + path
    
    if params:
        # Filter out None values
        filtered_params = {k: v for k, v in params.items() if v is not None}
        if filtered_params:
            query_string = urlencode(filtered_params)
            url += '?' + query_string
    
    return url


def is_yandex_afisha_url(url: str) -> bool:
    """
    Checks if a URL belongs to the Yandex Afisha domain.
    
    Args:
        url: The URL to check.
        
    Returns:
        True if the URL's domain is 'afisha.yandex.ru', False otherwise.
    """
    if not url:
        return False
    
    domain = extract_domain(url)
    return domain == 'afisha.yandex.ru'


def extract_event_id_from_url(url: str) -> Optional[str]:
    """
    Extracts an event identifier from a Yandex Afisha event URL path.

    It assumes a URL structure like `/moscow/category/event-name/...` and
    returns the `event-name` part.
    
    Args:
        url: The Yandex Afisha event URL.
        
    Returns:
        The event ID string or None if it cannot be extracted.
    """
    if not url or not is_yandex_afisha_url(url):
        return None
    
    try:
        parsed = urlparse(url)
        path_parts = parsed.path.strip('/').split('/')
        
        # URL format: /moscow/category/event-name or /moscow/category/event-name/sessions
        if len(path_parts) >= 3 and path_parts[0] == 'moscow':
            # Return the event name part
            event_name = path_parts[2]
            if event_name and event_name not in ['sessions', 'reviews']:
                return event_name
                
    except Exception:
        pass
    
    return None


def get_category_from_url(url: str) -> Optional[str]:
    """
    Extracts the category name from a Yandex Afisha URL path.

    It assumes a URL structure like `/moscow/category/...` and returns the
    `category` part.
    
    Args:
        url: The Yandex Afisha URL.
        
    Returns:
        The category name string or None if it cannot be extracted.
    """
    if not url or not is_yandex_afisha_url(url):
        return None
    
    try:
        parsed = urlparse(url)
        path_parts = parsed.path.strip('/').split('/')
        
        # URL format: /moscow/category/...
        if len(path_parts) >= 2 and path_parts[0] == 'moscow':
            category = path_parts[1]
            if category and category not in ['selections', 'places', 'media']:
                return category
                
    except Exception:
        pass
    
    return None


def clean_url_for_display(url: str, max_length: int = 60) -> str:
    """
    Cleans and truncates a URL to make it suitable for display in a UI.

    It removes the scheme and 'www.' prefix and intelligently truncates the
    path if the URL exceeds the maximum length.
    
    Args:
        url: The URL to clean.
        max_length: The maximum desired length for the display URL.
        
    Returns:
        A cleaned and potentially truncated URL string.
    """
    if not url:
        return ""
    
    try:
        parsed = urlparse(url)
        
        # Start with domain
        display_url = parsed.netloc
        
        # Remove www.
        if display_url.startswith('www.'):
            display_url = display_url[4:]
        
        # Add path if there's room
        if parsed.path and parsed.path != '/':
            path = parsed.path
            # Remove trailing slash
            if path.endswith('/'):
                path = path[:-1]
            
            if len(display_url + path) <= max_length:
                display_url += path
            else:
                # Truncate path
                available_length = max_length - len(display_url) - 3  # For "..."
                if available_length > 10:  # Only if meaningful length remains
                    display_url += path[:available_length] + "..."
        
        return display_url
        
    except Exception:
        # Fallback to simple truncation
        if len(url) <= max_length:
            return url
        return url[:max_length - 3] + "..."


def is_image_url(url: str) -> bool:
    """
    Checks if a URL likely points to an image file.

    The check is based on the file extension in the URL path.
    
    Args:
        url: The URL to check.
        
    Returns:
        True if the URL has a common image file extension, False otherwise.
    """
    if not url:
        return False
    
    try:
        parsed = urlparse(url)
        path = parsed.path.lower()
        
        image_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg', '.bmp'}
        return any(path.endswith(ext) for ext in image_extensions)
        
    except Exception:
        return False


def add_url_params(url: str, **params) -> str:
    """
    Safely adds or updates query parameters on an existing URL.

    This function preserves existing query parameters and correctly encodes
    the new ones.
    
    Args:
        url: The base URL, which may or may not have existing parameters.
        **params: Keyword arguments to be added as query parameters.
        
    Returns:
        The URL with the new parameters added.
    """
    if not url:
        return url
    
    try:
        parsed = urlparse(url)
        query_params = parse_qs(parsed.query, keep_blank_values=True)
        
        # Add new parameters
        for key, value in params.items():
            if value is not None:
                query_params[key] = [str(value)]
        
        # Rebuild query string
        query = urlencode(query_params, doseq=True)
        return urlunparse(parsed._replace(query=query))
        
    except Exception:
        return url