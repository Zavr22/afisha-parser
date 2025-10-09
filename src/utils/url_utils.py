"""URL utilities for validation and normalization."""

from typing import Optional
from urllib.parse import urlparse, urljoin, parse_qs, urlencode, urlunparse
import re


def normalize_url(url: str, base_url: Optional[str] = None) -> Optional[str]:
    """
    Normalize and clean URL.
    
    Args:
        url: URL to normalize
        base_url: Base URL for relative URLs
        
    Returns:
        Normalized URL or None if invalid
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
    Check if URL is valid.
    
    Args:
        url: URL to validate
        
    Returns:
        True if URL is valid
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
    Extract domain from URL.
    
    Args:
        url: URL to extract domain from
        
    Returns:
        Domain string or None if invalid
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
    Check if two URLs are from the same domain.
    
    Args:
        url1: First URL
        url2: Second URL
        
    Returns:
        True if same domain
    """
    domain1 = extract_domain(url1)
    domain2 = extract_domain(url2)
    
    return domain1 is not None and domain1 == domain2


def build_url(base_url: str, path: str, **params) -> str:
    """
    Build URL from base URL, path, and query parameters.
    
    Args:
        base_url: Base URL
        path: URL path
        **params: Query parameters
        
    Returns:
        Complete URL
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
    Check if URL is from Yandex Afisha.
    
    Args:
        url: URL to check
        
    Returns:
        True if Yandex Afisha URL
    """
    if not url:
        return False
    
    domain = extract_domain(url)
    return domain == 'afisha.yandex.ru'


def extract_event_id_from_url(url: str) -> Optional[str]:
    """
    Extract event ID from Yandex Afisha URL.
    
    Args:
        url: Yandex Afisha event URL
        
    Returns:
        Event ID or None if not found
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
    Extract category from Yandex Afisha URL.
    
    Args:
        url: Yandex Afisha URL
        
    Returns:
        Category name or None if not found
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
    Clean URL for display purposes.
    
    Args:
        url: URL to clean
        max_length: Maximum display length
        
    Returns:
        Cleaned URL for display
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
    Check if URL points to an image.
    
    Args:
        url: URL to check
        
    Returns:
        True if URL appears to be an image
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
    Add parameters to existing URL.
    
    Args:
        url: Base URL
        **params: Parameters to add
        
    Returns:
        URL with added parameters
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