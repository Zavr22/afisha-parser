"""Data validation utilities."""

from typing import Dict, Any, List, Optional
import re
from datetime import datetime
import html
from urllib.parse import urlparse

from ..models import EventCreate
from ..exceptions import ValidationException


def validate_event_data(event_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate and clean event data.
    
    Args:
        event_data: Raw event data
        
    Returns:
        Validated and cleaned event data
        
    Raises:
        ValidationException: If validation fails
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
    """
    Sanitize HTML content, removing dangerous elements.
    
    Args:
        text: HTML text to sanitize
        
    Returns:
        Sanitized text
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
    """
    Validate URL format.
    
    Args:
        url: URL to validate
        
    Returns:
        True if URL is valid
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
    Validate price format.
    
    Args:
        price: Price string to validate
        
    Returns:
        True if price format is valid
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
    """
    Validate category name.
    
    Args:
        category: Category to validate
        
    Returns:
        True if category is valid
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
    Validate date string format.
    
    Args:
        date_str: Date string to validate
        
    Returns:
        True if date format is reasonable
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
    """
    Clean and validate a single event.
    
    Args:
        raw_event: Raw event data from scraper
        
    Returns:
        Cleaned and validated event data or None if invalid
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
    """
    Validate a batch of events.
    
    Args:
        events: List of raw event data
        
    Returns:
        List of validated events (may be shorter than input)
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
    """
    Remove duplicate events based on URL.
    
    Args:
        events: List of events
        
    Returns:
        Deduplicated list of events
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
    Validate scraping configuration.
    
    Args:
        config_dict: Configuration dictionary
        
    Returns:
        True if configuration is valid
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