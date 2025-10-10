"""
A service for detecting and handling CAPTCHA challenges during scraping.

This module provides a `CaptchaService` class that can be used to identify
CAPTCHA elements on a page and delegate their resolution to registered handlers.
It includes a default handler that waits for manual user intervention.
"""

import asyncio
from typing import Dict, Any, Callable, Optional
from datetime import datetime

from ..utils.logging import LoggerMixin
from ..exceptions.scraping import CaptchaError


class CaptchaService(LoggerMixin):
    """
    A service for managing CAPTCHA detection and resolution strategies.

    This service can be configured with different handlers for various types of
    CAPTCHAs (e.g., Yandex SmartCaptcha, reCAPTCHA). If no specific handler is
    registered for a detected CAPTCHA type, it falls back to a default mechanism
    that pauses the scraper and waits for manual intervention.
    """
    
    def __init__(self, timeout: int = 120):
        """
        Initializes the CAPTCHA service.
        
        Args:
            timeout: The maximum time in seconds to wait for a CAPTCHA to be
                     resolved manually by the default handler.
        """
        self.timeout = timeout
        self.captcha_handlers: Dict[str, Callable] = {}
    
    def register_handler(self, captcha_type: str, handler: Callable) -> None:
        """
        Registers a custom handler function for a specific CAPTCHA type.

        This allows for extending the service with automated solving logic, for
        example, by integrating with a third-party CAPTCHA solving service.
        
        Args:
            captcha_type: A string identifier for the CAPTCHA type (e.g., 'yandex').
            handler: An awaitable function that takes a context dictionary and
                     returns True on successful resolution, False otherwise.
        """
        self.captcha_handlers[captcha_type] = handler
        self.logger.info(f"Registered CAPTCHA handler: {captcha_type}")
    
    async def detect_captcha(self, page_source: str, current_url: str = None) -> Optional[str]:
        """
        Detects if a CAPTCHA is present on the page by searching for keywords.
        
        Args:
            page_source: The HTML source code of the web page.
            current_url: The URL of the current page (for context, not used yet).
            
        Returns:
            A string representing the detected CAPTCHA type (e.g., 'yandex') if found,
            otherwise None.
        """
        # Yandex SmartCaptcha detection
        if any(keyword in page_source for keyword in [
            'Я не робот', 'SmartCaptcha', 'captcha', 'robot-verification'
        ]):
            return 'yandex'
        
        # Other CAPTCHA types can be added here
        if 'recaptcha' in page_source.lower():
            return 'recaptcha'
        
        return None
    
    async def handle_captcha(
        self, 
        captcha_type: str, 
        context: Dict[str, Any]
    ) -> bool:
        """
        Delegates CAPTCHA resolution to the appropriate registered handler.

        If a specific handler for the `captcha_type` exists, it is called.
        Otherwise, it falls back to the default manual resolution handler.
        
        Args:
            captcha_type: The type of CAPTCHA that was detected.
            context: A dictionary containing context for the handler, which might
                     include the web driver instance, page URL, etc.
            
        Returns:
            True if the CAPTCHA was resolved successfully, False otherwise.
        """
        if captcha_type not in self.captcha_handlers:
            self.logger.warning(f"No handler registered for CAPTCHA type: {captcha_type}")
            return await self._default_captcha_handler(context)
        
        try:
            handler = self.captcha_handlers[captcha_type]
            result = await handler(context)
            
            if result:
                self.logger.info(f"CAPTCHA resolved successfully: {captcha_type}")
            else:
                self.logger.warning(f"CAPTCHA resolution failed: {captcha_type}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"CAPTCHA handler error: {e}")
            return False
    
    async def _default_captcha_handler(self, context: Dict[str, Any]) -> bool:
        """
        The default CAPTCHA handler that waits for manual user intervention.

        This method logs a message prompting the user to solve the CAPTCHA in
        the browser, saves a screenshot for reference, and polls until the
        CAPTCHA is no longer detected or the timeout is reached.
        
        Args:
            context: The context dictionary, expected to contain a 'driver' key
                     with the Selenium WebDriver instance.
            
        Returns:
            True if the CAPTCHA was resolved within the timeout period.

        Raises:
            CaptchaError: If the timeout is reached before the CAPTCHA is solved.
        """
        self.logger.warning("=" * 60)
        self.logger.warning("🔴 CAPTCHA DETECTED!")
        self.logger.warning("=" * 60)
        self.logger.warning(f"⏰ Waiting up to {self.timeout} seconds...")
        self.logger.warning("📝 Please solve the CAPTCHA manually in the browser")
        self.logger.warning("✅ Parser will continue automatically after resolution")
        self.logger.warning("=" * 60)
        
        # Save screenshot if driver is available
        driver = context.get('driver')
        if driver:
            try:
                screenshot_path = f"captcha_{int(datetime.now().timestamp())}.png"
                driver.save_screenshot(screenshot_path)
                self.logger.info(f"Screenshot saved: {screenshot_path}")
            except Exception as e:
                self.logger.debug(f"Could not save screenshot: {e}")
        
        start_time = datetime.now()
        check_interval = 2  # Check every 2 seconds
        
        while (datetime.now() - start_time).total_seconds() < self.timeout:
            # Check if CAPTCHA is still present
            if driver:
                try:
                    page_source = driver.page_source
                    captcha_type = await self.detect_captcha(page_source)
                    
                    if not captcha_type:
                        elapsed = int((datetime.now() - start_time).total_seconds())
                        self.logger.info("=" * 60)
                        self.logger.info(f"✅ CAPTCHA resolved in {elapsed} seconds!")
                        self.logger.info("🚀 Continuing with scraping...")
                        self.logger.info("=" * 60)
                        await asyncio.sleep(2)  # Small delay after resolution
                        return True
                        
                except Exception as e:
                    self.logger.debug(f"Error checking CAPTCHA status: {e}")
            
            # Show progress
            elapsed = int((datetime.now() - start_time).total_seconds())
            remaining = self.timeout - elapsed
            if elapsed % 10 == 0:  # Every 10 seconds
                self.logger.info(f"⏳ Waiting... {remaining}s remaining")
            
            await asyncio.sleep(check_interval)
        
        # Timeout reached
        self.logger.error("=" * 60)
        self.logger.error(f"⏰ Timeout ({self.timeout}s) reached")
        self.logger.error("❌ CAPTCHA was not resolved")
        self.logger.error("=" * 60)
        
        raise CaptchaError("CAPTCHA resolution timeout")
    
    async def wait_for_manual_resolution(
        self, 
        driver, 
        max_wait: int = None
    ) -> bool:
        """
        A convenience method to directly invoke the manual resolution process.
        
        Args:
            driver: The Selenium WebDriver instance.
            max_wait: An optional override for the maximum wait time in seconds.
                      If not provided, the service's default timeout is used.
            
        Returns:
            True if the CAPTCHA was resolved successfully.
        """
        timeout = max_wait or self.timeout
        context = {'driver': driver}
        
        return await self._default_captcha_handler(context)
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Retrieves statistics about the CAPTCHA service's current state.

        Returns:
            A dictionary containing the list of registered handlers and the
            configured timeout.
        """
        return {
            "registered_handlers": list(self.captcha_handlers.keys()),
            "timeout": self.timeout,
            "status": "active"
        }