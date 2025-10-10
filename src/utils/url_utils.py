"""URL utilities for validation and normalization."""

from typing import Optional
from urllib.parse import urlparse, urljoin, parse_qs, urlencode, urlunparse
import re


def normalize_url(url: str, base_url: Optional[str] = None) -> Optional[str]:
    """Normalizes and cleans a URL.

    This function performs several normalization steps:
    - Resolves relative URLs against a base URL.
    - Ensures a scheme is present.
    - Converts the domain to lowercase and removes 'www.'
    - Removes common tracking parameters from the query string.
    - Removes the URL fragment.

    Args:
        url: The URL string to normalize.
        base_url: An optional base URL to resolve relative URLs.

    Returns:
        The normalized URL string, or None if the URL is invalid.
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
    """Checks if a string is a valid HTTP/HTTPS URL.

    Args:
        url: The URL string to validate.

    Returns:
        True if the URL is valid, False otherwise.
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
    """Extracts the domain name from a URL.

    The domain is converted to lowercase and the 'www.' prefix is removed.

    Args:
        url: The URL to extract the domain from.

    Returns:
        The extracted domain name as a string, or None if the URL is invalid.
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
    """Checks if two URLs belong to the same domain.

    Args:
        url1: The first URL.
        url2: The second URL.

    Returns:
        True if the URLs share the same domain, False otherwise.
    """
    domain1 = extract_domain(url1)
    domain2 = extract_domain(url2)
    
    return domain1 is not None and domain1 == domain2


def build_url(base_url: str, path: str, **params) -> str:
    """Constructs a URL from a base URL, a path, and query parameters.

    Args:
        base_url: The base URL (e.g., 'https://example.com').
        path: The path component of the URL (e.g., '/search').
        **params: Keyword arguments to be used as query parameters.

    Returns:
        The fully constructed URL string.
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
    """Checks if a URL belongs to the Yandex.Afisha domain.

    Args:
        url: The URL to check.

    Returns:
        True if the URL is a Yandex.Afisha URL, False otherwise.
    """
    if not url:
        return False
    
    domain = extract_domain(url)
    return domain == 'afisha.yandex.ru'


def extract_event_id_from_url(url: str) -> Optional[str]:
    """Extracts the event name (ID) from a Yandex.Afisha event URL.

    Args:
        url: The Yandex.Afisha event URL.

    Returns:
        The event ID string, or None if it cannot be extracted.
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
    """Extracts the category name from a Yandex.Afisha URL.

    Args:
        url: The Yandex.Afisha URL.

    Returns:
        The category name string, or None if it cannot be extracted.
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
    """Cleans and truncates a URL for display purposes.

    This function removes the 'www.' prefix and truncates the path to fit
    within the specified maximum length.

    Args:
        url: The URL to clean.
        max_length: The maximum length of the displayed URL.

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
    """Checks if a URL appears to point to an image file based on its extension.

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
    """Adds or updates query parameters in a URL.

    Args:
        url: The original URL.
        **params: Keyword arguments representing the query parameters to add or update.

    Returns:
        The new URL with the added or updated parameters.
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