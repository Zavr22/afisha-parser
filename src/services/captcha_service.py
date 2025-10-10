"""CAPTCHA handling service."""

import asyncio
from typing import Dict, Any, Callable, Optional
from datetime import datetime

from ..utils.logging import LoggerMixin
from ..exceptions.scraping import CaptchaError


class CaptchaService(LoggerMixin):
    """A service dedicated to detecting and handling CAPTCHA challenges.

    This service can be extended with custom handlers for different types of
    CAPTCHAs. If no specific handler is registered, it defaults to a manual
    resolution mode, where it waits for a user to solve the CAPTCHA in the browser.
    """
    
    def __init__(self, timeout: int = 120):
        """Initializes the CaptchaService.

        Args:
            timeout: The default maximum time in seconds to wait for a CAPTCHA
                     to be resolved.
        """
        self.timeout = timeout
        self.captcha_handlers: Dict[str, Callable] = {}
    
    def register_handler(self, captcha_type: str, handler: Callable) -> None:
        """Registers a custom handler function for a specific type of CAPTCHA.

        Args:
            captcha_type: The identifier for the CAPTCHA type (e.g., 'yandex').
            handler: An awaitable function that takes a context dictionary and
                     is responsible for solving the CAPTCHA.
        """
        self.captcha_handlers[captcha_type] = handler
        self.logger.info(f"Registered CAPTCHA handler: {captcha_type}")
    
    async def detect_captcha(self, page_source: str, current_url: str = None) -> Optional[str]:
        """Analyzes the HTML of a page to detect the presence of a CAPTCHA.

        Args:
            page_source: The HTML source code of the page to check.
            current_url: The URL of the page, for context.

        Returns:
            A string identifying the type of CAPTCHA detected (e.g., 'yandex'),
            or None if no CAPTCHA is found.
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
        """Dispatches the CAPTCHA handling to a registered handler or the default handler.

        Args:
            captcha_type: The type of CAPTCHA that was detected.
            context: A dictionary containing relevant information for the handler,
                     such as the Selenium WebDriver instance.

        Returns:
            True if the CAPTCHA was successfully resolved, False otherwise.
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
        """The default handler for CAPTCHAs, which waits for manual user intervention.

        This method logs instructions for the user, saves a screenshot of the page,
        and polls until the CAPTCHA is no longer detected.

        Args:
            context: A dictionary that may contain the 'driver' instance.

        Returns:
            True if the CAPTCHA is resolved within the timeout period.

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
        """A convenience method to directly invoke the manual resolution process.

        Args:
            driver: The Selenium WebDriver instance.
            max_wait: An optional override for the maximum wait time in seconds.

        Returns:
            True if the CAPTCHA is resolved successfully.
        """
        timeout = max_wait or self.timeout
        context = {'driver': driver}
        
        return await self._default_captcha_handler(context)
    
    def get_stats(self) -> Dict[str, Any]:
        """Retrieves statistics about the CAPTCHA service.

        Returns:
            A dictionary containing information about the registered handlers and timeout.
        """
        return {
            "registered_handlers": list(self.captcha_handlers.keys()),
            "timeout": self.timeout,
            "status": "active"
        }