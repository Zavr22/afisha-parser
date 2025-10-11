"""
A concrete implementation of the `AfishaScraper` for the Yandex.Afisha website,
using Selenium and `undetected-chromedriver` to control a web browser.

This scraper is designed to handle the complexities of a modern, JavaScript-heavy
website, including dynamic content loading, popups, and CAPTCHAs.
"""

import asyncio
import random
import time
from datetime import datetime
from urllib.parse import urlparse
from typing import List, Dict, Optional, AsyncIterator
from pathlib import Path
import json

import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    NoSuchWindowException,
    WebDriverException,
)

from ..base import AfishaScraper
from ...models.event import EventCreate
from ...exceptions.scraping import ScrapingError, CaptchaError, RateLimitError
from ...utils.logging import LoggerMixin
from ...utils.retry import retry_with_backoff, RetryConfig
from ...config import config


class SeleniumAfishaScraper(AfishaScraper, LoggerMixin):
    """
    A scraper for Yandex Afisha that uses a Selenium-controlled browser.

    This class implements the `AfishaScraper` interface to scrape event data.
    It leverages `undetected-chromedriver` to appear more like a regular user,
    reducing the likelihood of being blocked. It includes logic for scrolling,
    handling popups, and waiting for manual CAPTCHA solutions.
    """

    def __init__(self, config: dict = None):
        """
        Initializes the SeleniumAfishaScraper.

        Args:
            config: A dictionary for configuration. It can also load settings
                    from a JSON file specified by the 'config_file' key or
                    from 'configs/afisha/scraper.json' by default.
        """
        super().__init__(config)
        # Load optional scraper config from JSON file and merge
        try:
            cfg_path = Path(self.config.get('config_file') or 'configs/afisha/scraper.json')
            if cfg_path.exists():
                file_cfg = json.loads(cfg_path.read_text(encoding='utf-8'))
                # Explicit config values override file values
                merged = {**file_cfg, **(self.config or {})}
                self.config = merged
        except Exception:
            # Ignore config file errors to avoid blocking startup
            pass
        self.driver = None
        base = self.config.get('base_url', 'https://afisha.yandex.ru/moscow')
        self.base_url = str(base) if base is not None else 'https://afisha.yandex.ru/moscow'
        self.user_agent = self.config.get('user_agent', 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36')
        self.headless = self.config.get('headless', True)
        self.max_categories = self.config.get('max_categories', None)
        self.parse_selections = self.config.get('parse_selections', True)
        self.parse_event_details = self.config.get('parse_event_details', False)
        self.max_events_for_details = self.config.get('max_events_for_details', 10)

    async def initialize(self) -> None:
        """
        Initializes and launches the `undetected-chromedriver` instance.

        Sets various browser options to mimic a real user and avoid detection.

        Raises:
            ScrapingError: If the browser fails to start.
        """
        self.logger.info("Starting Chrome with undetected-chromedriver...")
        options = uc.ChromeOptions()
        options.add_argument(f'user-agent={self.user_agent}')
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--lang=ru-RU')
        if self.headless:
            options.add_argument('--headless=new')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')

        try:
            loop = asyncio.get_event_loop()
            import ssl
            ssl._create_default_https_context = ssl._create_unverified_context
            self.driver = await loop.run_in_executor(
                None,
                lambda: uc.Chrome(options=options, version_main=None, use_subprocess=True)
            )
            self.driver.set_page_load_timeout(60)
            self.logger.info("Chrome started successfully")
        except Exception as e:
            self.logger.error(f"Failed to start Chrome: {e}")
            raise ScrapingError(f"Failed to initialize browser: {e}")

    async def cleanup(self) -> None:
        """Closes the browser instance and releases all associated resources."""
        if self.driver:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self.driver.quit)
            self.driver = None
        self.logger.info("Browser closed")

    def _driver_alive_sync(self) -> bool:
        """Synchronously checks if the browser driver is still running."""
        try:
            if not self.driver:
                return False
            handles = self.driver.window_handles
            return bool(handles)
        except Exception:
            return False

    async def _ensure_driver_ready(self) -> None:
        """
        Ensures the browser driver is running and ready.

        If the driver is not alive, it will be cleaned up and re-initialized.
        """
        loop = asyncio.get_event_loop()
        alive = await loop.run_in_executor(None, self._driver_alive_sync)
        if not alive:
            self.logger.warning("Browser window missing; reinitializing Chrome...")
            await self.cleanup()
            await self.initialize()

    def _human_like_delay(self, min_sec: float = 1, max_sec: float = 3) -> None:
        """Pauses execution for a random duration to mimic human behavior."""
        time.sleep(random.uniform(min_sec, max_sec))

    async def _human_like_delay_async(self, min_sec: float = 1, max_sec: float = 3) -> None:
        """Asynchronously pauses execution for a random duration."""
        await asyncio.sleep(random.uniform(min_sec, max_sec))

    async def _close_popups_async(self) -> None:
        """Attempts to find and close common popups or overlays on the page."""
        try:
            await self._human_like_delay_async(1, 2)
            close_buttons = [
                '//button[@aria-label="Закрыть"]',
                '//button[contains(text(), "Закрыть")]',
            ]
            for xpath in close_buttons:
                try:
                    button = self.driver.find_element(By.XPATH, xpath)
                    button.click()
                    self.logger.debug("Closed popup")
                    await self._human_like_delay_async(0.5, 1)
                    break
                except NoSuchElementException:
                    continue
        except Exception as e:
            self.logger.debug(f"No popups to close: {e}")

    async def _scroll_page_async(self, scrolls: int = 5) -> None:
        """
        Scrolls the page down multiple times to trigger lazy-loaded content.

        Args:
            scrolls: The number of times to scroll the page.
        """
        for i in range(scrolls):
            scroll_to = random.randint(300, 800)
            self.driver.execute_script(f'window.scrollTo(0, {scroll_to})')
            await self._human_like_delay_async(0.5, 1.5)
            self.driver.execute_script('window.scrollTo(0, document.body.scrollHeight)')
            await self._human_like_delay_async(1, 2)
            self.logger.debug(f"Scroll {i + 1}/{scrolls}")

    def _check_for_captcha(self) -> bool:
        """Checks the page source for indicators of a CAPTCHA challenge."""
        try:
            page_source = self.driver.page_source
            return 'Я не робот' in page_source or 'SmartCaptcha' in page_source
        except Exception:
            return False

    async def _wait_for_captcha_solution(self, max_wait_seconds: int = 120) -> bool:
        """
        Waits for a CAPTCHA to be solved manually.

        This method will save a screenshot of the page and then poll repeatedly
        to see if the CAPTCHA has been resolved.

        Args:
            max_wait_seconds: The maximum time to wait for the solution.

        Returns:
            True if the CAPTCHA was solved within the time limit.

        Raises:
            CaptchaError: If the timeout is reached.
        """
        if not self._check_for_captcha():
            return True
        self.logger.warning("🔴 CAPTCHA detected! Waiting for manual solution...")
        try:
            log_dir = config.logging.log_dir
            log_dir.mkdir(parents=True, exist_ok=True)
            screenshot_path = log_dir / f'captcha_{int(time.time())}.png'
            self.driver.save_screenshot(str(screenshot_path))
            self.logger.info(f"Screenshot saved: {screenshot_path}")
        except Exception as e:
            self.logger.debug(f"Could not save screenshot: {e}")

        start_time = time.time()
        while time.time() - start_time < max_wait_seconds:
            if not self._check_for_captcha():
                elapsed = int(time.time() - start_time)
                self.logger.info(f"✅ CAPTCHA solved in {elapsed} seconds!")
                await asyncio.sleep(2)
                return True
            await asyncio.sleep(2)
        self.logger.error(f"⏰ CAPTCHA timeout ({max_wait_seconds}s)")
        raise CaptchaError("CAPTCHA was not solved within timeout")

    @retry_with_backoff(config=RetryConfig(max_attempts=3, base_delay=1.0))
    async def get_categories(self) -> List[Dict]:
        """
        Retrieves a list of available event categories from the Yandex Afisha homepage.

        It navigates to the base URL, handles any initial popups or CAPTCHAs,
        and then extracts category links from the page's navigation elements.
        If extraction fails, it falls back to a predefined list of default categories.

        Returns:
            A list of dictionaries, each representing a category.

        Raises:
            ScrapingError: If categories cannot be extracted after all retries.
        """
        self.logger.info("Extracting categories...")
        loop = asyncio.get_event_loop()
        await self._ensure_driver_ready()
        try:
            await loop.run_in_executor(None, self.driver.get, str(self.base_url))
        except (NoSuchWindowException, WebDriverException) as e:
            if 'no such window' in str(e).lower() or 'disconnected' in str(e).lower():
                self.logger.warning("Window error during navigation; restarting browser and retrying...")
                try:
                    await self.cleanup()
                except Exception:
                    pass
                await self.initialize()
                await loop.run_in_executor(None, self.driver.get, str(self.base_url))
            else:
                raise
        await asyncio.sleep(random.uniform(3, 5))

        if self._check_for_captcha():
            await self._wait_for_captcha_solution(180)

        await self._close_popups_async()
        categories: List[Dict] = []
        try:
            await asyncio.sleep(random.uniform(3, 5))
            category_selectors = [
                '//a[contains(@href, "/moscow/")]',
                '//nav//a[contains(@href, "/moscow/")]',
                '//header//a[contains(@href, "/moscow/")]',
            ]
            for selector in category_selectors:
                try:
                    elements = self.driver.find_elements(By.XPATH, selector)
                    self.logger.debug(f"Found {len(elements)} elements with selector")
                    if len(elements) > 3:
                        for element in elements:
                            try:
                                href = element.get_attribute('href')
                                text = element.text.strip()
                                if not href or not text:
                                    continue
                                if any(skip in href for skip in ['selections', 'places', 'media', 'filters']):
                                    continue
                                if '/moscow/' in href:
                                    parts = href.split('/moscow/')
                                    if len(parts) > 1:
                                        category_name = parts[1].split('?')[0].strip('/')
                                        if category_name and category_name not in [c['name'] for c in categories]:
                                            categories.append({
                                                'name': category_name,
                                                'title': text,
                                                'url': href
                                            })
                            except Exception as e:
                                self.logger.debug(f"Error processing element: {e}")
                                continue
                        if len(categories) > 5:
                            break
                except Exception as e:
                    self.logger.debug(f"Selector failed: {e}")
                    continue

            if len(categories) < 3:
                self.logger.warning("Using default categories")
                default_categories = [
                    ('cinema', 'Кино'),
                    ('theatre', 'Театр'),
                    ('concert', 'Концерты'),
                    ('standup', 'Стендап'),
                    ('exhibition', 'Выставки'),
                    ('kids', 'Детям'),
                ]
                categories = [
                    {
                        'name': name,
                        'title': title,
                        'url': f'{self.base_url}/{name}?source=menu'
                    }
                    for name, title in default_categories
                ]

            if self.max_categories:
                categories = categories[:self.max_categories]
            self.logger.info(f"Found {len(categories)} categories: {[c['name'] for c in categories]}")
            return categories
        except Exception as e:
            self.logger.error(f"Error extracting categories: {e}")
            raise ScrapingError(f"Failed to extract categories: {e}")

    async def scrape_category(self, category: Dict) -> AsyncIterator[EventCreate]:
        """
        Scrapes events from a specific category page and its sub-selections.

        This asynchronous generator navigates to the category URL, scrolls the
        page to load events, and yields `EventCreate` objects. It will also
        find and scrape "selection" sub-pages within that category if enabled.

        Args:
            category: A dictionary representing the category to scrape.

        Yields:
            `EventCreate` objects for each event found.

        Raises:
            ScrapingError: If a fatal error occurs during category scraping.
        """
        self.logger.info(f"Scraping category: {category['title']}")
        try:
            loop = asyncio.get_event_loop()
            await self._ensure_driver_ready()
            try:
                await loop.run_in_executor(None, self.driver.get, str(category['url']))
            except (NoSuchWindowException, WebDriverException) as e:
                if 'no such window' in str(e).lower() or 'disconnected' in str(e).lower():
                    self.logger.warning("Window error during category nav; restarting and retrying...")
                    try:
                        await self.cleanup()
                    except Exception:
                        pass
                    await self.initialize()
                    await loop.run_in_executor(None, self.driver.get, str(category['url']))
                else:
                    raise
            await asyncio.sleep(random.uniform(3, 5))

            if self._check_for_captcha():
                await self._wait_for_captcha_solution(120)

            await self._close_popups_async()
            await asyncio.sleep(random.uniform(2, 4))
            await self._scroll_page_async(scrolls=3)

            async for event in self._parse_events_from_page(category['name']):
                yield event

            if self.parse_selections:
                selections = await self._get_selections(category['name'])
                for selection in selections:
                    try:
                        self.logger.info(f"Parsing selection: {selection['name']}")
                        await self._ensure_driver_ready()
                        try:
                            await loop.run_in_executor(None, self.driver.get, str(selection['url']))
                        except (NoSuchWindowException, WebDriverException) as e:
                            if 'no such window' in str(e).lower() or 'disconnected' in str(e).lower():
                                self.logger.warning("Window error on selection nav; restarting and retrying...")
                                try:
                                    await self.cleanup()
                                except Exception:
                                    pass
                                await self.initialize()
                                await loop.run_in_executor(None, self.driver.get, str(selection['url']))
                            else:
                                raise
                        await asyncio.sleep(random.uniform(2, 3))

                        if self._check_for_captcha():
                            await self._wait_for_captcha_solution(90)

                        async for event in self._parse_events_from_page(category['name']):
                            yield event
                    except Exception as e:
                        self.logger.error(f"Error parsing selection {selection['name']}: {e}")
                        continue
        except Exception as e:
            self.logger.error(f"Error scraping category {category['title']}: {e}")
            raise ScrapingError(f"Failed to scrape category: {e}")

    async def _get_selections(self, category: str) -> List[Dict]:
        """
        Finds and extracts sub-category "selections" from the current page.

        Args:
            category: The name of the parent category.

        Returns:
            A list of dictionaries, each representing a found selection.
        """
        try:
            self.logger.debug(f"Finding selections for category: {category}")
            selections: List[Dict] = []
            selection_elements = self.driver.find_elements(
                By.XPATH,
                f'//a[contains(@href, "/selections/") and contains(@href, "{category}")]'
            )
            for elem in selection_elements:
                try:
                    href = elem.get_attribute('href')
                    if not href:
                        continue
                    try:
                        h2 = elem.find_element(By.XPATH, './/h2')
                        name = h2.text.strip()
                    except Exception:
                        name = elem.text.strip() or "Selection"
                    if href and name:
                        selections.append({'name': name, 'url': href})
                except Exception as e:
                    self.logger.debug(f"Error processing selection element: {e}")
                    continue

            max_selections = self.config.get('max_selections_per_category', 5)
            if max_selections and len(selections) > max_selections:
                selections = selections[:max_selections]
            self.logger.info(f"Found {len(selections)} selections for {category}")
            return selections
        except Exception as e:
            self.logger.error(f"Error getting selections: {e}")
            return []

    async def get_events(self, category_url: str, max_events: int = 10) -> List[EventCreate]:
        """
        A convenience method to scrape a limited number of events from a single URL.

        Args:
            category_url: The URL of the category page to scrape.
            max_events: The maximum number of events to return.

        Returns:
            A list of `EventCreate` objects.
        """
        try:
            parsed = urlparse(str(category_url))
            category_name = ''
            parts = [p for p in parsed.path.split('/') if p]
            if 'moscow' in parts:
                idx = parts.index('moscow')
                if idx + 1 < len(parts):
                    category_name = parts[idx + 1]
            if not category_name and '/moscow/' in str(category_url):
                category_name = str(category_url).split('/moscow/')[1].split('?')[0].strip('/').split('/')[0]
            category = {
                'name': category_name or 'other',
                'title': (category_name or 'other').title(),
                'url': str(category_url),
            }
        except Exception:
            category = {'name': 'other', 'title': 'Other', 'url': str(category_url)}

        events: List[EventCreate] = []
        async for event in self.scrape_category(category):
            events.append(event)
            if max_events and len(events) >= max_events:
                break
        return events

    async def _parse_events_from_page(self, category: str) -> AsyncIterator[EventCreate]:
        """
        Parses all event elements visible on the current page.

        This is the core logic for extracting event data from a list page.
        It finds event containers, extracts data from each, and yields
        `EventCreate` objects.

        Args:
            category: The category name to assign to the found events.

        Yields:
            An `EventCreate` object for each successfully parsed event.
        """
        try:
            await asyncio.sleep(random.uniform(3, 5))
            await self._click_show_more_buttons()
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            await asyncio.sleep(random.uniform(1, 2))
            event_elements = self._find_event_elements()
            if not event_elements:
                self.logger.warning(f"No events found for category: {category}")
                return
            seen_urls = set()
            for idx, element in enumerate(event_elements[:50]):
                try:
                    event_data = self._extract_event_data(element, category)
                    if not event_data or not event_data.get('url'):
                        continue
                    if event_data['url'] in seen_urls:
                        continue
                    seen_urls.add(event_data['url'])
                    event = EventCreate(
                        title=event_data['title'],
                        url=event_data['url'],
                        category=category,
                        description=event_data.get('description'),
                        date=event_data.get('date'),
                        price=event_data.get('price'),
                        venue=event_data.get('venue'),
                        image=event_data.get('image')
                    )
                    self.logger.debug(f"Parsed event: {event.title[:60]}")
                    yield event
                except Exception as e:
                    self.logger.debug(f"Error parsing event {idx}: {e}")
                    continue
        except Exception as e:
            self.logger.error(f"Error parsing events from page: {e}")

    async def _click_show_more_buttons(self) -> None:
        """Finds and clicks 'Show more' buttons to load more events on the page."""
        max_clicks = 15
        clicks_made = 0
        for _ in range(max_clicks):
            try:
                show_more_button = self.driver.find_element(
                    By.XPATH,
                    '//button[@data-test-id="eventsList.more" or contains(text(), "Показать ещё")]'
                )
                if show_more_button.is_displayed() and show_more_button.is_enabled():
                    self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", show_more_button)
                    await asyncio.sleep(random.uniform(0.5, 1))
                    show_more_button.click()
                    clicks_made += 1
                    self.logger.debug(f"Clicked 'Show more' button ({clicks_made}/{max_clicks})")
                    await asyncio.sleep(random.uniform(1, 2))
                else:
                    break
            except Exception:
                break
        if clicks_made > 0:
            self.logger.info(f"✓ Clicked 'Show more' {clicks_made} times")

    def _find_event_elements(self) -> List:
        """
        Tries multiple XPath selectors to find the list of event elements on the page.

        Returns:
            A list of Selenium WebElement objects, each representing an event card.
        """
        xpath_selectors = [
            '//div[@class="DggLY9"]',
            '//a[@data-test-id="eventCard.link"]',
        ]
        for xpath in xpath_selectors:
            try:
                elements = self.driver.find_elements(By.XPATH, xpath)
                self.logger.debug(f"XPath '{xpath}': found {len(elements)} elements")
                if len(elements) >= 3:
                    self.logger.info(f"Using XPath '{xpath}': found {len(elements)} event elements")
                    return elements
            except Exception as e:
                self.logger.debug(f"XPath {xpath} failed: {e}")
                continue
        return []

    def _extract_event_data(self, element, category: str) -> Optional[Dict]:
        """
        Extracts structured data from a single event WebElement.

        Args:
            element: The Selenium WebElement for the event card.
            category: The category name to associate with this event.

        Returns:
            A dictionary of extracted event data, or None if extraction fails.
        """
        try:
            tag_name = element.tag_name.lower()
            title = None
            url = None
            description = None
            image_url = None

            if tag_name == 'div':
                try:
                    h2 = element.find_element(By.XPATH, './/h2[@data-test-id="eventCard.eventInfoTitle"]')
                    title = h2.text.strip()
                except Exception:
                    try:
                        h2 = element.find_element(By.XPATH, './/h2')
                        title = h2.text.strip()
                    except Exception:
                        pass
                try:
                    link = element.find_element(By.XPATH, './/a[@data-test-id="eventCard.link"]')
                    url = link.get_attribute('href')
                except Exception:
                    try:
                        link = element.find_element(By.XPATH, f'.//a[contains(@href, "/moscow/{category}/")]')
                        url = link.get_attribute('href')
                    except Exception:
                        pass
                try:
                    ul = element.find_element(By.XPATH, './/ul[@data-test-id="eventCard.eventInfoDetails"]')
                    details = [li.text.strip() for li in ul.find_elements(By.XPATH, './/li')]
                    description = ' • '.join(details) if details else None
                except Exception:
                    pass
                try:
                    img = element.find_element(By.XPATH, './/img')
                    image_url = img.get_attribute('src') or img.get_attribute('data-src')
                except Exception:
                    pass
            elif tag_name == 'a':
                url = element.get_attribute('href')
                try:
                    container = element.find_element(By.XPATH, './ancestor::div[@class="DggLY9"]')
                    h2 = container.find_element(By.XPATH, './/h2[@data-test-id="eventCard.eventInfoTitle"]')
                    title = h2.text.strip()
                    try:
                        ul = container.find_element(By.XPATH, './/ul[@data-test-id="eventCard.eventInfoDetails"]')
                        details = [li.text.strip() for li in ul.find_elements(By.XPATH, './/li')]
                        description = ' • '.join(details) if details else None
                    except Exception:
                        pass
                    try:
                        img = container.find_element(By.XPATH, './/img')
                        image_url = img.get_attribute('src') or img.get_attribute('data-src')
                    except Exception:
                        pass
                except Exception:
                    if url:
                        parts = url.split('/')
                        for part in reversed(parts):
                            if part and part != 'moscow' and category not in part:
                                name = part.split('?')[0]
                                if name and len(name) > 3:
                                    title = name.replace('-', ' ').replace('_', ' ').title()
                                    break
            else:
                return None

            if not title or not url or len(title) < 3:
                return None
            if any(x in url for x in ['/selections/', '/places/', '/filters']):
                return None

            date_text = None
            try:
                date_elements = element.find_elements(By.XPATH, './/*[contains(@class, "date") or contains(@class, "Date") or self::time]')
                if date_elements:
                    date_text = date_elements[0].text.strip() or date_elements[0].get_attribute('datetime')
            except Exception:
                pass
            price = None
            try:
                price_elements = element.find_elements(By.XPATH, './/*[contains(@class, "price") or contains(@class, "Price")]')
                if price_elements:
                    price = price_elements[0].text.strip()
            except Exception:
                pass
            venue = None
            try:
                venue_elements = element.find_elements(By.XPATH, './/*[contains(@class, "venue") or contains(@class, "place") or contains(@class, "Venue") or contains(@class, "Place")]')
                if venue_elements:
                    venue = venue_elements[0].text.strip()
            except Exception:
                pass

            return {
                'title': title[:500],
                'url': url,
                'category': category,
                'description': description[:1000] if description else None,
                'date': date_text,
                'price': price,
                'venue': venue,
                'image': image_url,
                'scraped_at': datetime.utcnow()
            }
        except Exception as e:
            self.logger.debug(f"Error extracting event data: {e}")
            return None

    async def scrape_event_details(self, event_url: str) -> Optional[Dict]:
        """
        Scrapes additional, detailed information from a specific event page.

        Args:
            event_url: The URL of the event's detail page.

        Returns:
            A dictionary containing the detailed information, or None if scraping fails.
        """
        try:
            self.logger.debug(f"Scraping event details: {event_url}")
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self.driver.get, event_url)
            await asyncio.sleep(random.uniform(2, 3))
            details: Dict = {}
            try:
                h1 = self.driver.find_element(By.XPATH, '//h1')
                details['full_title'] = h1.text.strip()
            except Exception:
                pass
            try:
                desc_selectors = [
                    '//div[@data-test-id="event.description"]',
                    '//div[contains(@class, "Description")]//p',
                    '//div[contains(@class, "description")]',
                ]
                for selector in desc_selectors:
                    try:
                        desc_elem = self.driver.find_element(By.XPATH, selector)
                        text = desc_elem.text.strip()
                        if text and len(text) > 50:
                            details['full_description'] = text[:2000]
                            break
                    except Exception:
                        continue
            except Exception:
                pass
            try:
                price_elements = self.driver.find_elements(By.XPATH, '//*[contains(@data-test-id, "price") and contains(text(), "₽")]')
                if price_elements:
                    prices = [p.text.strip() for p in price_elements if '₽' in p.text]
                    details['prices'] = prices[:10]
            except Exception:
                pass
            try:
                schedule_elem = self.driver.find_element(By.XPATH, '//*[contains(@data-test-id, "schedule")]')
                if schedule_elem:
                    details['has_schedule'] = True
            except Exception:
                pass
            try:
                time_elements = self.driver.find_elements(By.XPATH, '//time')
                if time_elements:
                    dates = []
                    for time_elem in time_elements[:10]:
                        datetime_attr = time_elem.get_attribute('datetime')
                        text = time_elem.text.strip()
                        if datetime_attr or text:
                            dates.append(datetime_attr or text)
                    if dates:
                        details['dates'] = dates
            except Exception:
                pass
            self.logger.debug(f"Extracted details: {list(details.keys())}")
            return details
        except Exception as e:
            self.logger.error(f"Error scraping event details: {e}")
            return None
