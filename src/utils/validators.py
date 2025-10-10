"""Data validation utilities."""

from typing import Dict, Any, List, Optional
import re
from datetime import datetime
import html
from urllib.parse import urlparse

from ..models import EventCreate
from ..exceptions import ValidationException


def validate_event_data(event_data: Dict[str, Any]) -> Dict[str, Any]:
    """Validates raw event data by attempting to create an `EventCreate` model.

    This function serves as a high-level validator that leverages the Pydantic
    model's built-in validation rules.

    Args:
        event_data: A dictionary of raw event data.

    Returns:
        A dictionary of the validated event data.

    Raises:
        ValidationException: If the data fails to validate against the `EventCreate` model.
    """
    try:
        # Create EventCreate instance for validation
        validated_event = EventCreate(**event_data)
        return validated_event.dict(exclude_none=True)
        
    except Exception as e:
        raise ValidationException(
            f"Event validation failed: {str(e)}",
            model="Event"
        )


def sanitize_html(text: str) -> str:
    """Removes potentially dangerous HTML elements like <script> and <style> tags.

    This function also strips all other HTML tags, keeping only the text content,
    and normalizes whitespace.

    Args:
        text: The HTML string to sanitize.

    Returns:
        The sanitized text content.
    """
    if not text:
        return text
    
    # Decode HTML entities
    text = html.unescape(text)
    
    # Remove script and style tags
    text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL | re.IGNORECASE)
    
    # Remove all HTML tags but keep content
    text = re.sub(r'<[^>]+>', '', text)
    
    # Clean up whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text


def validate_url(url: str) -> bool:
    """Validates that a string is a well-formed HTTP or HTTPS URL.

    Args:
        url: The URL string to validate.

    Returns:
        True if the URL is valid, False otherwise.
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
    """Validates if a string matches common price formats.

    Args:
        price: The price string to validate.

    Returns:
        True if the price string is considered valid, False otherwise.
    """
    if not price:
        return True  # Price is optional
    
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
    """Validates a category name.

    It checks if the category is one of the predefined valid categories or is a
    non-empty string.

    Args:
        category: The category name to validate.

    Returns:
        True if the category is valid, False otherwise.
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
    """Validates if a string appears to be a reasonable date or time format.

    Args:
        date_str: The date string to validate.

    Returns:
        True if the string matches a common date/time pattern, False otherwise.
    """
    if not date_str:
        return True  # Date is optional
    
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
    """Performs a comprehensive cleaning and validation of a single raw event dictionary.

    This function checks for required fields, cleans HTML, validates URLs and
    other fields, and truncates long text fields.

    Args:
        raw_event: A dictionary of raw event data.

    Returns:
        A cleaned and validated dictionary of event data, or None if the
        event is considered invalid.
    """
    if not raw_event or not isinstance(raw_event, dict):
        return None
    
    # Required fields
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
    
    # Copy additional fields
    for field in ['full_title', 'full_description', 'prices', 'dates', 'has_schedule']:
        if field in raw_event and raw_event[field] is not None:
            cleaned[field] = raw_event[field]
    
    return cleaned


def batch_validate_events(events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Validates a batch of raw event dictionaries.

    Args:
        events: A list of raw event dictionaries.

    Returns:
        A new list containing only the events that passed validation.
    """
    validated_events = []
    
    for event in events:
        try:
            cleaned_event = clean_and_validate_event(event)
            if cleaned_event:
                validated_events.append(cleaned_event)
        except Exception:
            # Skip invalid events
            continue
    
    return validated_events


def deduplicate_events(events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Removes duplicate events from a list based on their URL.

    Args:
        events: A list of event dictionaries.

    Returns:
        A new list of event dictionaries with duplicates removed.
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
    """Validates a dictionary containing scraping configuration.

    This function checks for the presence and validity of required configuration fields.

    Args:
        config_dict: The dictionary of configuration to validate.

    Returns:
        True if the configuration is valid, False otherwise.
    """
    required_fields = ['base_url', 'max_categories', 'captcha_wait_timeout']
    
    for field in required_fields:
        if field not in config_dict:
            return False
    
    # Validate specific fields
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