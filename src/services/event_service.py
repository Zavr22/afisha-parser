"""
The main orchestrator service for the event scraping process.

This service coordinates the interactions between the various components of the
application, including the scrapers, data processing, storage, and other
utility services. It is responsible for managing the entire lifecycle of a
scraping job, from session creation to final data storage.
"""

import asyncio
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional, AsyncIterator
from contextlib import asynccontextmanager

import structlog

from ..config import config
from ..models.event import Event, EventCreate  
from ..models.session import ScrapingSession, ScrapingSessionCreate, ScrapingStats, SessionStatus
from ..scrapers import ScraperFactory, AfishaScraper
from ..utils.logging import LoggerMixin
from ..utils.retry import retry_with_backoff
from ..utils.rate_limiter import RateLimiter
from ..exceptions.service_exceptions import ServiceException
from ..exceptions.scraping import ScrapingError
from .data_processing_service import DataProcessingService
from .storage_service import StorageService
from .captcha_service import CaptchaService


class EventScrapingService(LoggerMixin):
    """
    Orchestrates the entire event scraping process.

    This class acts as the central coordinator, bringing together all the necessary
    services to perform a complete scraping run. Its responsibilities include:
    - Managing and tracking scraping sessions.
    - Applying rate limiting and retry logic to external requests.
    - Orchestrating the data pipeline: scrape -> process -> store.
    - Handling errors and providing a health check mechanism.
    """
    
    def __init__(
        self,
        storage_service: Optional[StorageService] = None,
        data_processing_service: Optional[DataProcessingService] = None,
        captcha_service: Optional[CaptchaService] = None,
        rate_limiter: Optional[RateLimiter] = None
    ):
        """
        Initializes the event scraping service with its dependencies.

        This uses dependency injection, allowing components to be easily swapped
        or mocked for testing.
        
        Args:
            storage_service: The service responsible for data persistence.
            data_processing_service: The service for cleaning and validating data.
            captcha_service: The service for handling CAPTCHA challenges.
            rate_limiter: The service for controlling request rates.
        """
        self.storage_service = storage_service or StorageService()
        self.data_processing_service = data_processing_service or DataProcessingService()
        self.captcha_service = captcha_service or CaptchaService()
        
        # Configure rate limiter (using default settings for now)
        self.rate_limiter = rate_limiter or RateLimiter(
            requests_per_minute=20,
            requests_per_hour=800,
            min_interval=1.0,
            burst_size=3
        )
        
        self.scraper: Optional[AfishaScraper] = None
        self.current_session: Optional[ScrapingSession] = None
    
    @asynccontextmanager
    async def scraping_session(self, **session_kwargs) -> AsyncIterator[ScrapingSession]:
        """
        Provides a context manager for managing a scraping session.

        This method handles the creation, tracking, and finalization of a
        `ScrapingSession`. It ensures that the session status is correctly
        updated to 'completed' on success or 'failed' on an exception.
        
        Args:
            **session_kwargs: Keyword arguments to be passed to the
                              `ScrapingSessionCreate` model.
            
        Yields:
            The active `ScrapingSession` object.
        """
        session_id = str(uuid.uuid4())
        
        # Create session
        session_create = ScrapingSessionCreate(
            headless_mode=config.browser.headless,
            user_agent=config.browser.user_agent,
            categories_to_scrape=session_kwargs.get('categories'),
            **session_kwargs
        )
        
        session = ScrapingSession(
            session_id=session_id,
            status=SessionStatus.RUNNING,
            **session_create.dict()
        )
        
        self.current_session = session
        
        try:
            # Save session to storage
            await self.storage_service.save_session(session)
            
            self.logger.info(
                "Scraping session started",
                session_id=session_id,
                config=session.config_snapshot
            )
            
            yield session
            
            # Mark as completed on successful exit
            session.status = SessionStatus.COMPLETED
            session.end_time = datetime.utcnow()
            
        except Exception as e:
            # Mark as failed on exception
            session.status = SessionStatus.FAILED
            session.end_time = datetime.utcnow()
            
            if not session.errors:
                session.errors = []
            
            session.errors.append({
                'timestamp': datetime.utcnow().isoformat(),
                'error_type': type(e).__name__,
                'error_message': str(e),
                'context': 'session_management'
            })
            
            self.log_error(e, {'session_id': session_id})
            raise
            
        finally:
            # Update session in storage with final status and stats
            await self.storage_service.update_session(session)
            
            self.logger.info(
                "Scraping session ended",
                session_id=session_id,
                status=session.status.value,
                duration=session.duration,
                stats=session.stats.dict()
            )
            
            self.current_session = None
    
    async def scrape_all_events(
        self,
        categories: Optional[List[str]] = None,
        max_events_per_category: Optional[int] = None
    ) -> List[Event]:
        """
        The main public method to start a full scraping run.

        This method orchestrates the entire process:
        1. Starts a new scraping session.
        2. Initializes the appropriate scraper.
        3. Fetches and filters categories.
        4. Iterates through categories, scraping events from each.
        5. Processes and validates the collected raw data.
        6. Saves the final, clean events to storage.
        
        Args:
            categories: An optional list of category names to scrape. If None,
                        all available categories are scraped.
            max_events_per_category: An optional limit on the number of events
                                     to scrape from each category.
            
        Returns:
            A list of the processed and validated `Event` objects.

        Raises:
            ServiceException: If a critical error occurs during the process.
        """
        async with self.scraping_session(categories=categories) as session:
            try:
                # Initialize scraper
                scraper_config = {
                    'base_url': config.scraping.base_url,
                    'user_agent': config.browser.user_agent,
                    'headless': config.browser.headless,
                    'max_categories': config.scraping.max_categories,
                    'parse_selections': config.scraping.parse_selections,
                    'parse_event_details': config.scraping.parse_event_details,
                    'max_events_for_details': config.scraping.max_events_for_details
                }
                
                scraper = ScraperFactory.create_scraper('selenium', scraper_config)
                
                try:
                    await scraper.initialize()
                    self.scraper = scraper
                    
                    # Get categories to scrape
                    target_categories = await scraper.get_categories()
                    
                    if categories:
                        # Filter to only requested categories
                        target_categories = [
                            cat for cat in target_categories 
                            if cat['name'] in categories
                        ]
                    
                    # Limit categories if configured
                    if config.scraping.max_categories:
                        target_categories = target_categories[:config.scraping.max_categories]
                    
                    session.stats.categories_processed = len(target_categories)
                    
                    all_events = []
                    
                    # Process each category
                    for idx, category in enumerate(target_categories, 1):
                        try:
                            self.logger.info(
                                "Processing category",
                                category=category['name'],
                                progress=f"{idx}/{len(target_categories)}"
                            )
                            
                            # Apply rate limiting between categories
                            if idx > 1:  # Skip rate limiting for first category
                                delay = await self.rate_limiter.acquire(weight=2)  # Categories are heavier
                                if delay > 0:
                                    self.logger.debug(f"Rate limit delay: {delay:.2f}s")
                            
                            # Scrape category with retry logic
                            category_events = []
                            async for event in self._scrape_category_with_retry(category, max_events_per_category):
                                category_events.append(event)
                            
                            if category_events:
                                all_events.extend(category_events)
                                session.stats.total_events_found += len(category_events)
                                
                                self.logger.info(
                                    "Category completed",
                                    category=category['name'],
                                    events_found=len(category_events),
                                    total_events=len(all_events)
                                )
                            
                        except Exception as e:
                            session.stats.errors_encountered += 1
                            self._record_session_error(session, e, {'category': category['name']})
                            
                            self.logger.error(
                                "Category processing failed",
                                category=category['name'],
                                error=str(e)
                            )
                            continue
                    
                    # Process and validate all collected events
                    processed_events = await self.data_processing_service.process_events(all_events)
                    
                    # Save the clean batch to storage
                    saved_count = await self.storage_service.save_events_batch(processed_events)
                    
                    # Update final session stats
                    session.stats.new_events_saved = saved_count
                    session.stats.duplicates_skipped = len(processed_events) - saved_count
                    
                    self.logger.info(
                        "Scraping completed",
                        total_found=session.stats.total_events_found,
                        new_saved=session.stats.new_events_saved,
                        duplicates=session.stats.duplicates_skipped,
                        categories=session.stats.categories_processed
                    )
                    
                    return processed_events
                    
                finally:
                    # Ensure scraper resources are cleaned up
                    if scraper:
                        await scraper.cleanup()
                    
            except Exception as e:
                session.stats.errors_encountered += 1
                self._record_session_error(session, e, {'context': 'main_scraping_loop'})
                raise ServiceException(
                    f"Scraping process failed: {str(e)}",
                    service="EventScrapingService",
                    context={'session_id': session.session_id}
                )
    
    @retry_with_backoff()
    async def _scrape_category_with_retry(
        self, 
        category: Dict[str, Any], 
        max_events: Optional[int]
    ) -> AsyncIterator[Event]:
        """
        A private helper to scrape a single category with retry logic.

        This method wraps the call to the scraper's `scrape_category` method
        with the `retry_with_backoff` decorator to handle transient errors.
        
        Args:
            category: The category dictionary to pass to the scraper.
            max_events: The maximum number of events to scrape for this category.
            
        Yields:
            `Event` instances from the category.

        Raises:
            Exception: Re-raises the exception from the scraper to allow the
                       retry decorator to handle it.
        """
        try:
            event_count = 0
            
            async for event in self.scraper.scrape_category(category):
                if max_events and event_count >= max_events:
                    self.logger.info(
                        "Reached max events limit for category",
                        category=category.get('name'),
                        max_events=max_events
                    )
                    break
                
                # Convert EventCreate -> Event to apply model defaults
                event_dict = event.dict()
                yield Event(**event_dict)
                event_count += 1
            
        except Exception as e:
            self.logger.warning(
                "Category scraping failed, will retry",
                category=category.get('name'),
                error=str(e)
            )
            raise  # Let retry decorator handle it
    
    def _record_session_error(
        self, 
        session: ScrapingSession, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> None:
        """
        A private helper to record an error in the current session object.

        Args:
            session: The active `ScrapingSession`.
            error: The exception that occurred.
            context: A dictionary with context about where the error happened.
        """
        if not session.errors:
            session.errors = []
        
        session.errors.append({
            'timestamp': datetime.utcnow().isoformat(),
            'error_type': type(error).__name__,
            'error_message': str(error),
            'context': context
        })
    
    async def get_session_stats(self, session_id: str) -> Optional[ScrapingStats]:
        """
        Retrieves the statistics for a specific scraping session from storage.
        
        Args:
            session_id: The unique identifier of the session.
            
        Returns:
            A `ScrapingStats` object for the session, or None if not found.
        """
        session = await self.storage_service.get_session(session_id)
        return session.stats if session else None
    
    async def cancel_session(self, session_id: str) -> bool:
        """
        Cancels a currently active scraping session.
        
        Args:
            session_id: The identifier of the session to cancel.
            
        Returns:
            True if the session was found and cancelled, False otherwise.
        """
        if self.current_session and self.current_session.session_id == session_id:
            self.current_session.status = SessionStatus.CANCELLED
            
            if self.scraper:
                await self.scraper.cleanup()
            
            self.logger.info("Scraping session cancelled", session_id=session_id)
            return True
        
        return False
    
    async def health_check(self) -> Dict[str, Any]:
        """
        Performs a health check of the service and its dependencies.
        
        Returns:
            A dictionary containing the health status of the main service
            and its components (storage, rate limiter, etc.).
        """
        health = {
            'service': 'EventScrapingService',
            'status': 'healthy',
            'timestamp': datetime.utcnow().isoformat(),
            'components': {}
        }
        
        try:
            # Check storage service
            storage_health = await self.storage_service.health_check()
            health['components']['storage'] = storage_health
            
            # Check rate limiter
            rate_limiter_stats = self.rate_limiter.get_stats()
            health['components']['rate_limiter'] = {
                'status': 'healthy',
                'stats': rate_limiter_stats
            }
            
            # Check current session
            if self.current_session:
                health['components']['current_session'] = {
                    'session_id': self.current_session.session_id,
                    'status': self.current_session.status.value,
                    'duration': self.current_session.duration,
                    'events_found': self.current_session.stats.total_events_found
                }
            
        except Exception as e:
            health['status'] = 'unhealthy'
            health['error'] = str(e)
        
        return health
