"""
A collection of text processing and normalization utilities.

This module provides a suite of functions for cleaning, normalizing, and
extracting specific pieces of information from raw text. These are commonly
used after scraping web content to prepare it for storage or further processing.

Functions include:
- `clean_text`: A general-purpose text cleaner.
- `normalize_whitespace`: Standardizes spaces and newlines.
- `extract_price`, `extract_date`, `extract_numbers`, `extract_phone_numbers`,
  `extract_emails`, `extract_urls`: Functions to extract specific data types.
- `sanitize_filename`: Creates safe filenames from arbitrary text.
- `truncate_text`: Shortens text to a specified length.
- `contains_cyrillic`: Checks for the presence of Cyrillic characters.
- `remove_emojis`: Strips emoji characters from text.
"""

import re
from typing import Optional, List, Union
from datetime import datetime
import html


def clean_text(text: Optional[str]) -> Optional[str]:
    """
    Performs a comprehensive cleaning and normalization of a text string.

    This function applies a series of cleaning steps:
    1. Decodes HTML entities (e.g., `&amp;` becomes `&`).
    2. Normalizes whitespace using `normalize_whitespace`.
    3. Removes Unicode control characters.
    4. Removes zero-width characters.
    
    Args:
        text: The input string to clean.
        
    Returns:
        The cleaned text, or None if the input was None, empty, or only whitespace.
    """
    if not text or not isinstance(text, str):
        return None
    
    # Decode HTML entities
    text = html.unescape(text)
    
    # Remove extra whitespace and normalize
    text = normalize_whitespace(text)
    
    # Remove control characters
    text = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F-\x9F]', '', text)
    
    # Remove zero-width characters
    text = re.sub(r'[\u200B-\u200D\uFEFF]', '', text)
    
    return text.strip() if text.strip() else None


def normalize_whitespace(text: str) -> str:
    """
    Normalizes all whitespace within a string.

    This function collapses any sequence of whitespace characters (spaces, tabs,
    newlines) into a single space, and multiple consecutive newlines into a

    single newline. It also strips leading/trailing whitespace.
    
    Args:
        text: The input string.
        
    Returns:
        The string with normalized whitespace.
    """
    if not text:
        return text
    
    # Replace multiple whitespace with single space
    text = re.sub(r'\s+', ' ', text)
    
    # Replace multiple newlines with single newline
    text = re.sub(r'\n\s*\n', '\n', text)
    
    return text.strip()


def extract_price(text: str) -> Optional[str]:
    """
    Extracts price information from a string using common Russian patterns.

    It looks for numbers followed by currency symbols (₽, руб) or keywords
    like "от" (from) and "до" (to). It also recognizes keywords for free
    events like "бесплатно" or "свободный вход".
    
    Args:
        text: The text containing price information.
        
    Returns:
        A formatted price string (e.g., "500 ₽", "Бесплатно") or None if no
        price information is found.
    """
    if not text:
        return None
    
    # Russian ruble patterns
    ruble_patterns = [
        r'(\d{1,3}(?:\s?\d{3})*)\s*₽',  # 1 000 ₽
        r'(\d{1,3}(?:\s?\d{3})*)\s*руб',  # 1000 руб
        r'(\d{1,3}(?:\s?\d{3})*)\s*рублей',  # 1000 рублей
        r'от\s+(\d{1,3}(?:\s?\d{3})*)\s*₽',  # от 500 ₽
        r'до\s+(\d{1,3}(?:\s?\d{3})*)\s*₽',  # до 2000 ₽
    ]
    
    for pattern in ruble_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            price = match.group(1).replace(' ', '')
            return f"{price} ₽"
    
    # Free event patterns
    free_patterns = [
        r'бесплатно',
        r'свободный\s+вход',
        r'вход\s+свободный',
        r'free',
        r'0\s*₽',
    ]
    
    for pattern in free_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            return "Бесплатно"
    
    return None


def extract_date(text: str) -> Optional[str]:
    """
    Extracts the first matching date or time string from text.

    It searches for various common Russian date formats (e.g., "15 декабря 2023",
    "15.12.2023"), relative dates ("сегодня", "завтра"), and time formats ("19:30").
    
    Args:
        text: The text containing date information.
        
    Returns:
        The first found date or time string, or None if nothing matches.
    """
    if not text:
        return None
    
    # Russian date patterns
    date_patterns = [
        # "15 декабря 2023"
        r'(\d{1,2})\s+(января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)\s+(\d{4})',
        # "15 дек 2023"
        r'(\d{1,2})\s+(янв|фев|мар|апр|май|июн|июл|авг|сен|окт|ноя|дек)\s+(\d{4})',
        # "2023-12-15"
        r'(\d{4})-(\d{1,2})-(\d{1,2})',
        # "15.12.2023"
        r'(\d{1,2})\.(\d{1,2})\.(\d{4})',
        # "сегодня", "завтра"
        r'(сегодня|завтра|вчера)',
        # "15 декабря"
        r'(\d{1,2})\s+(января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)',
    ]
    
    for pattern in date_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(0)
    
    # Time patterns
    time_patterns = [
        r'(\d{1,2}):(\d{2})',  # 19:30
        r'(\d{1,2})\s*ч\s*(\d{2})?',  # 19ч 30 or 19ч
    ]
    
    for pattern in time_patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(0)
    
    return None


def sanitize_filename(filename: str) -> str:
    """
    Sanitizes a string to make it a safe filename for most file systems.

    This function replaces reserved characters (`<>:"/\\|?*`) with underscores,
    removes control characters, and truncates the name to a reasonable length.
    
    Args:
        filename: The original string to be used as a filename.
        
    Returns:
        A sanitized, safe-to-use filename string.
    """
    if not filename:
        return "unnamed"
    
    # Remove or replace problematic characters
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    
    # Remove control characters
    filename = re.sub(r'[\x00-\x1F\x7F]', '', filename)
    
    # Limit length
    if len(filename) > 200:
        filename = filename[:197] + "..."
    
    # Ensure not empty
    return filename.strip() or "unnamed"


def truncate_text(text: str, max_length: int, suffix: str = "...") -> str:
    """
    Truncates a string to a specified maximum length, appending a suffix.

    If the original text is shorter than or equal to `max_length`, it is
    returned unchanged.
    
    Args:
        text: The text to truncate.
        max_length: The maximum desired length of the final string, including the suffix.
        suffix: The suffix to append to the truncated text.
        
    Returns:
        The truncated text.
    """
    if not text or len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix


def extract_numbers(text: str) -> List[int]:
    """
    Extracts all integer numbers from a string.
    
    Args:
        text: The input string.
        
    Returns:
        A list of all integers found in the string.
    """
    if not text:
        return []
    
    numbers = re.findall(r'\d+', text)
    return [int(num) for num in numbers]


def contains_cyrillic(text: str) -> bool:
    """
    Checks if a string contains any Cyrillic characters.
    
    Args:
        text: The text to check.
        
    Returns:
        True if the text contains any Cyrillic characters, False otherwise.
    """
    if not text:
        return False
    
    return bool(re.search(r'[а-яё]', text, re.IGNORECASE))


def extract_phone_numbers(text: str) -> List[str]:
    """
    Extracts phone numbers from a string based on common Russian formats.
    
    Args:
        text: The text to search for phone numbers.
        
    Returns:
        A list of all phone number strings found.
    """
    if not text:
        return []
    
    # Russian phone number patterns
    patterns = [
        r'\+7\s*\(?\d{3}\)?\s*\d{3}[-\s]?\d{2}[-\s]?\d{2}',  # +7 (xxx) xxx-xx-xx
        r'8\s*\(?\d{3}\)?\s*\d{3}[-\s]?\d{2}[-\s]?\d{2}',    # 8 (xxx) xxx-xx-xx
        r'\(?\d{3}\)?\s*\d{3}[-\s]?\d{2}[-\s]?\d{2}',        # (xxx) xxx-xx-xx
    ]
    
    phones = []
    for pattern in patterns:
        matches = re.findall(pattern, text)
        phones.extend(matches)
    
    return phones


def extract_emails(text: str) -> List[str]:
    """
    Extracts all valid email addresses from a string.
    
    Args:
        text: The text to search for email addresses.
        
    Returns:
        A list of all email address strings found.
    """
    if not text:
        return []
    
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    return re.findall(email_pattern, text)


def extract_urls(text: str) -> List[str]:
    """
    Extracts all HTTP and HTTPS URLs from a string.
    
    Args:
        text: The text to search for URLs.
        
    Returns:
        A list of all URL strings found.
    """
    if not text:
        return []
    
    url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+[^\s<>"{}|\\^`\[\].,;!?]'
    return re.findall(url_pattern, text)


def remove_emojis(text: str) -> str:
    """
    Removes a wide range of emoji and symbol characters from a string.
    
    Args:
        text: The input string.
        
    Returns:
        The string with emoji characters removed.
    """
    if not text:
        return text
    
    # Unicode ranges for emojis
    emoji_pattern = re.compile(
        "["
        "\U0001F600-\U0001F64F"  # emoticons
        "\U0001F300-\U0001F5FF"  # symbols & pictographs
        "\U0001F680-\U0001F6FF"  # transport & map symbols
        "\U0001F1E0-\U0001F1FF"  # flags (iOS)
        "\U00002500-\U00002BEF"  # chinese char
        "\U00002702-\U000027B0"
        "\U00002702-\U000027B0"
        "\U000024C2-\U0001F251"
        "\U0001f926-\U0001f937"
        "\U00010000-\U0010ffff"
        "\u2640-\u2642"
        "\u2600-\u2B55"
        "\u200d"
        "\u23cf"
        "\u23e9"
        "\u231a"
        "\ufe0f"  # dingbats
        "\u3030"
        "]+",
        re.UNICODE
    )
    
    return emoji_pattern.sub('', text)