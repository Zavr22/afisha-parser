"""
Service Layer Package.

This package encapsulates the core business logic of the application, organized
into distinct services. Each service has a specific responsibility, promoting
a clean, modular architecture (Service-Oriented Architecture).

This approach makes the system easier to understand, maintain, and test, as
the concerns of scraping orchestration, data processing, and storage are
cleanly separated.

Key Services:
- `EventScrapingService`: The main orchestrator for the entire scraping process.
- `DataProcessingService`: Handles cleaning, validation, and transformation of data.
- `StorageService`: Manages all interactions with the database.
- `CaptchaService`: Provides utilities for detecting and handling CAPTCHAs.
"""

from .event_service import EventScrapingService
from .data_processing_service import DataProcessingService  
from .storage_service import StorageService
from .captcha_service import CaptchaService

__all__ = [
    "EventScrapingService",
    "DataProcessingService",
    "StorageService", 
    "CaptchaService",
]