"""
A collection of data validation and sanitization utilities.

This module provides functions to validate, clean, and structure the data
retrieved during scraping before it is stored or processed further. It includes
helpers for validating specific data types like URLs and prices, as well as
comprehensive functions for processing entire event objects.
"""

from typing import Dict, Any, List, Optional
import re
from datetime import datetime
import html
from urllib.parse import urlparse

from ..models import EventCreate
from ..exceptions import ValidationException


def validate_event_data(event_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validates and cleans raw event data using the `EventCreate` Pydantic model.

    This function serves as a strict validation layer, ensuring that the data
    conforms to the defined model schema before further processing.
    
    Args:
        event_data: A dictionary containing the raw event data.
        
    Returns:
        A dictionary with the validated and cleaned event data.
        
    Raises:
        ValidationException: If the data fails to validate against the `EventCreate` model.
    """
    try:
        # Create EventCreate instance for validation and type coercion
        validated_event = EventCreate(**event_data)
        return validated_event.dict(exclude_none=True)
        
    except Exception as e:
        raise ValidationException(
            f"Event validation failed: {str(e)}",
            model="Event"
        )


def sanitize_html(text: str) -> str:
    """
    Sanitizes a string of HTML content, removing potentially harmful elements.

    This function removes `<script>` and `<style>` tags entirely and then
    strips all other HTML tags, keeping only the inner text content.
    
    Args:
        text: The HTML string to sanitize.
        
    Returns:
        The sanitized text content.
    """
    if not text:
        return text
    
    # Decode HTML entities like &amp;
    text = html.unescape(text)
    
    # Remove script and style tags and their content
    text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL | re.IGNORECASE)
    
    # Remove all remaining HTML tags but keep their content
    text = re.sub(r'<[^>]+>', '', text)
    
    # Clean up resulting whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text


def validate_url(url: str) -> bool:
    """
    Performs a basic validation of a URL's format.
    
    Args:
        url: The URL string to validate.
        
    Returns:
        True if the URL has a scheme ('http' or 'https') and a network location,
        False otherwise.
    """
    if not url:
        return False
    
    try:
        result = urlparse(url)
        return all([
            result.scheme in ('http', 'https'),
            result.netloc,
            '.' in result.netloc
        ])
    except Exception:
        return False


def validate_price(price: str) -> bool:
    """
    Validates a price string against a set of common Russian currency formats.
    
    Args:
        price: The price string to validate.
        
    Returns:
        True if the price string matches a known format, False otherwise.
    """
    if not price:
        return True  # Price is an optional field
    
    # Common price patterns
    patterns = [
        r'^\d+\s*₽$',  # 1000 ₽
        r'^\d+\s*руб\.?$',  # 1000 руб
        r'^от\s+\d+\s*₽$',  # от 500 ₽
        r'^до\s+\d+\s*₽$',  # до 2000 ₽
        r'^бесплатно$',  # Free
        r'^free$',  # Free (English)
        r'^\d+\s*-\s*\d+\s*₽$',  # 500-1000 ₽
    ]
    
    return any(re.match(pattern, price.strip(), re.IGNORECASE) for pattern in patterns)


def validate_category(category: str) -> bool:
    """
    Validates a category name against a predefined set of allowed categories.
    
    Args:
        category: The category name to validate.
        
    Returns:
        True if the category is in the allowed set or is a non-empty string,
        False otherwise.
    """
    if not category:
        return False
    
    # Valid category patterns
    valid_categories = {
        'cinema', 'theatre', 'concert', 'standup', 'exhibition', 
        'kids', 'sport', 'dance', 'festival', 'other'
    }
    
    return category.lower() in valid_categories or len(category.strip()) > 0


def validate_date_string(date_str: str) -> bool:
    """
    Performs a loose validation of a date string format.

    This function checks if the string contains substrings that resemble common
    date or time formats, rather than performing strict date parsing.
    
    Args:
        date_str: The date string to validate.
        
    Returns:
        True if the string contains a plausible date/time format, False otherwise.
    """
    if not date_str:
        return True  # Date is an optional field
    
    # Common date patterns
    patterns = [
        r'\d{1,2}\s+(января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)',
        r'\d{1,2}\.\d{1,2}\.\d{4}',
        r'\d{4}-\d{1,2}-\d{1,2}',
        r'\d{1,2}:\d{2}',
        r'(сегодня|завтра|вчера)',
        r'(пн|вт|ср|чт|пт|сб|вс)',
    ]
    
    return any(re.search(pattern, date_str.lower()) for pattern in patterns)


def clean_and_validate_event(raw_event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Performs a full cleaning and validation routine on a single raw event dictionary.

    This function applies various sanitization and validation helpers to each
    field of the event. It ensures required fields are present and that all
    data is clean and reasonably structured.
    
    Args:
        raw_event: A dictionary containing the raw event data from a scraper.
        
    Returns:
        A cleaned and validated event dictionary, or None if the event is
        deemed invalid (e.g., missing required fields).
    """
    if not raw_event or not isinstance(raw_event, dict):
        return None
    
    # Required fields check
    if not raw_event.get('title') or not raw_event.get('url'):
        return None
    
    cleaned = {}
    
    # Clean title
    title = raw_event.get('title', '').strip()
    if len(title) < 3 or len(title) > 500:
        return None
    cleaned['title'] = sanitize_html(title)
    
    # Validate URL
    url = raw_event.get('url', '').strip()
    if not validate_url(url):
        return None
    cleaned['url'] = url
    
    # Clean category
    category = raw_event.get('category', '').strip().lower()
    if not validate_category(category):
        return None
    cleaned['category'] = category
    
    # Clean optional fields
    description = raw_event.get('description')
    if description:
        description = sanitize_html(description.strip())
        if len(description) > 2000:
            description = description[:1997] + "..."
        cleaned['description'] = description
    
    # Clean date
    date = raw_event.get('date')
    if date:
        date = date.strip()
        if validate_date_string(date):
            cleaned['date'] = date
    
    # Clean price
    price = raw_event.get('price')
    if price:
        price = price.strip()
        if validate_price(price):
            cleaned['price'] = price
    
    # Clean venue
    venue = raw_event.get('venue')
    if venue:
        venue = sanitize_html(venue.strip())
        if len(venue) > 300:
            venue = venue[:297] + "..."
        cleaned['venue'] = venue
    
    # Validate image URL
    image = raw_event.get('image')
    if image and validate_url(image):
        cleaned['image'] = image
    
    # Add metadata
    cleaned['scraped_at'] = raw_event.get('scraped_at', datetime.utcnow())
    
    # Copy additional fields without modification
    for field in ['full_title', 'full_description', 'prices', 'dates', 'has_schedule']:
        if field in raw_event and raw_event[field] is not None:
            cleaned[field] = raw_event[field]
    
    return cleaned


def batch_validate_events(events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Validates a list of raw event dictionaries in a batch.

    This function iterates through a list of events, applies the
    `clean_and_validate_event` function to each, and returns a new list
    containing only the events that passed validation.
    
    Args:
        events: A list of raw event data dictionaries.
        
    Returns:
        A list of validated and cleaned event dictionaries. This list may be
        shorter than the input list if some events were invalid.
    """
    validated_events = []
    
    for event in events:
        try:
            cleaned_event = clean_and_validate_event(event)
            if cleaned_event:
                validated_events.append(cleaned_event)
        except Exception:
            # Silently skip events that cause an unexpected error during validation
            continue
    
    return validated_events


def deduplicate_events(events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Removes duplicate events from a list based on the event URL.

    It processes a list of event dictionaries and returns a new list where
    each URL appears only once. The first occurrence of each URL is kept.
    
    Args:
        events: A list of event dictionaries.
        
    Returns:
        A new list of events with duplicates removed.
    """
    seen_urls = set()
    unique_events = []
    
    for event in events:
        url = event.get('url')
        if url and url not in seen_urls:
            seen_urls.add(url)
            unique_events.append(event)
    
    return unique_events


def validate_scraping_config(config_dict: Dict[str, Any]) -> bool:
    """
    Performs a basic validation of a scraping configuration dictionary.
    
    Args:
        config_dict: The configuration dictionary to validate.
        
    Returns:
        True if the configuration contains the required keys and their values
        are of a reasonable type and format, False otherwise.
    """
    required_fields = ['base_url', 'max_categories', 'captcha_wait_timeout']
    
    for field in required_fields:
        if field not in config_dict:
            return False
    
    # Validate specific fields for type and value constraints
    try:
        base_url = config_dict['base_url']
        if not validate_url(str(base_url)):
            return False
        
        max_categories = config_dict['max_categories']
        if max_categories is not None and (not isinstance(max_categories, int) or max_categories < 1):
            return False
        
        timeout = config_dict['captcha_wait_timeout']
        if not isinstance(timeout, int) or timeout < 30:
            return False
            
    except (KeyError, TypeError, ValueError):
        return False
    
    return True