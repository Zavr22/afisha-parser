"""CAPTCHA handling service."""

import asyncio
from typing import Dict, Any, Callable, Optional
from datetime import datetime

from ..utils.logging import LoggerMixin
from ..exceptions.scraping import CaptchaError


class CaptchaService(LoggerMixin):
    """Service for handling CAPTCHA detection and resolution."""
    
    def __init__(self, timeout: int = 120):
        """
        Initialize CAPTCHA service.
        
        Args:
            timeout: Maximum time to wait for CAPTCHA resolution
        """
        self.timeout = timeout
        self.captcha_handlers: Dict[str, Callable] = {}
    
    def register_handler(self, captcha_type: str, handler: Callable) -> None:
        """
        Register a CAPTCHA handler for a specific type.
        
        Args:
            captcha_type: Type of CAPTCHA (e.g., 'yandex', 'recaptcha')
            handler: Handler function
        """
        self.captcha_handlers[captcha_type] = handler
        self.logger.info(f"Registered CAPTCHA handler: {captcha_type}")
    
    async def detect_captcha(self, page_source: str, current_url: str = None) -> Optional[str]:
        """
        Detect if CAPTCHA is present on the page.
        
        Args:
            page_source: HTML source of the page
            current_url: Current page URL
            
        Returns:
            CAPTCHA type if detected, None otherwise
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
        Handle CAPTCHA resolution.
        
        Args:
            captcha_type: Type of CAPTCHA detected
            context: Context information (page, driver, etc.)
            
        Returns:
            True if CAPTCHA was resolved successfully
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
        Default CAPTCHA handler - wait for manual resolution.
        
        Args:
            context: Context information
            
        Returns:
            True if CAPTCHA was resolved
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
        Wait for manual CAPTCHA resolution.
        
        Args:
            driver: WebDriver instance
            max_wait: Maximum wait time (uses self.timeout if None)
            
        Returns:
            True if resolved successfully
        """
        timeout = max_wait or self.timeout
        context = {'driver': driver}
        
        return await self._default_captcha_handler(context)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get CAPTCHA service statistics."""
        return {
            "registered_handlers": list(self.captcha_handlers.keys()),
            "timeout": self.timeout,
            "status": "active"
        }