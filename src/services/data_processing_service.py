"""Data processing service for event validation and cleaning."""

from typing import List, Dict, Any, Union

from ..models.event import Event, EventCreate
from ..utils.logging import LoggerMixin
from ..utils.text_processing import clean_text, extract_price
from ..utils.validators import validate_url, validate_date_string
from ..exceptions.service_exceptions import ServiceException


class DataProcessingService(LoggerMixin):
    """Service for processing and validating scraped event data."""
    
    def __init__(self):
        """Initialize the data processing service."""
        pass
    
    async def process_events(self, raw_events: List[Union[Dict[str, Any], Event, EventCreate]]) -> List[Event]:
        """
        Process and validate a list of raw event data.
        
        Args:
            raw_events: List of raw event dictionaries
            
        Returns:
            List of validated Event instances
        """
        processed_events = []
        
        for raw_event in raw_events:
            try:
                processed_event = await self.process_single_event(raw_event)
                if processed_event:
                    processed_events.append(processed_event)
            except Exception as e:
                self.logger.warning(
                    "Failed to process event",
                    event_title=raw_event.get('title', 'Unknown'),
                    error=str(e)
                )
                continue
        
        self.logger.info(f"Processed {len(processed_events)}/{len(raw_events)} events successfully")
        return processed_events
    
    async def process_single_event(self, raw_event: Union[Dict[str, Any], Event, EventCreate]) -> Event:
        """
        Process and validate a single event.
        
        Args:
            raw_event: Raw event dictionary
            
        Returns:
            Validated Event instance or None if invalid
        """
        try:
            # Normalize input to dict
            if hasattr(raw_event, 'dict'):
                raw = raw_event.dict()
            else:
                raw = dict(raw_event)

            # Clean and validate text fields
            title = clean_text(raw.get('title', ''))
            if not title or len(title) < 3:
                raise ValueError("Invalid or missing title")
            
            description = clean_text(raw.get('description')) if raw.get('description') else None
            venue = clean_text(raw.get('venue')) if raw.get('venue') else None
            
            # Validate URL
            url = str(raw.get('url', ''))
            if not validate_url(url):
                raise ValueError("Invalid URL")
            
            # Process price
            price_raw = raw.get('price')
            price = extract_price(price_raw) if price_raw else None
            
            # Process date
            date_raw = raw.get('date')
            date = date_raw if (date_raw and validate_date_string(str(date_raw))) else None
            
            # Validate category
            category = str(raw.get('category', '')).lower().strip()
            if not category:
                category = 'unknown'
            
            # Create Event instance
            event_data = {
                'title': title[:500],  # Limit title length
                'url': url,
                'category': category,
                'description': description[:2000] if description else None,  # Limit description
                'date': date,
                'price': price,
                'venue': venue[:200] if venue else None,  # Limit venue length
                'image': raw.get('image') or raw.get('image_url'),
            }
            
            return Event(**event_data)
            
        except Exception as e:
            self.logger.debug(f"Event processing failed: {e}")
            raise
    
    async def deduplicate_events(self, events: List[Event]) -> List[Event]:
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
            if event.url not in seen_urls:
                seen_urls.add(event.url)
                unique_events.append(event)
        
        duplicates_removed = len(events) - len(unique_events)
        if duplicates_removed > 0:
            self.logger.info(f"Removed {duplicates_removed} duplicate events")
        
        return unique_events
    
    async def validate_event_batch(self, events: List[Event]) -> Dict[str, Any]:
        """
        Validate a batch of events and return statistics.
        
        Args:
            events: List of events to validate
            
        Returns:
            Validation statistics
        """
        stats = {
            'total_events': len(events),
            'valid_events': 0,
            'events_with_prices': 0,
            'events_with_venues': 0,
            'events_with_descriptions': 0,
            'events_with_dates': 0,
            'categories': set()
        }
        
        for event in events:
            stats['valid_events'] += 1
            stats['categories'].add(event.category)
            
            if event.price:
                stats['events_with_prices'] += 1
            if event.venue:
                stats['events_with_venues'] += 1
            if event.description:
                stats['events_with_descriptions'] += 1
            if event.date:
                stats['events_with_dates'] += 1
        
        stats['categories'] = list(stats['categories'])
        return stats
