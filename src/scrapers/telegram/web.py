"""
Telegram channels scraper implementation (web summary pages).
"""

import asyncio
from dataclasses import dataclass
from pathlib import Path
from typing import List, Dict, Optional, AsyncIterator

import requests
from bs4 import BeautifulSoup

from ..base import AfishaScraper
from ...models.event import EventCreate
from ...utils.logging import LoggerMixin
from ...utils.retry import retry_with_backoff, RetryConfig
from ...utils.text_processing import clean_text, extract_price


@dataclass
class TelegramScraperConfig:
    channels_file: Path
    user_agent: str = (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/130.0.0.0 Safari/537.36"
    )
    max_channels: Optional[int] = None
    max_messages_per_channel: int = 20


class TelegramChannelScraper(AfishaScraper, LoggerMixin):
    def __init__(self, config: dict = None):
        super().__init__(config)
        channels_file = self.config.get('channels_file') or 'configs/telegram/channels.json'
        self.scraper_cfg = TelegramScraperConfig(
            channels_file=Path(channels_file),
            user_agent=str(self.config.get('user_agent') or self.config.get('browser_user_agent') or '' ) or TelegramScraperConfig.user_agent,
            max_channels=self.config.get('max_channels'),
            max_messages_per_channel=int(self.config.get('max_messages_per_channel', 20)),
        )
        self.session: Optional[requests.Session] = None

    async def initialize(self) -> None:
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': self.scraper_cfg.user_agent})
        self.logger.info("Telegram scraper initialized")

    async def cleanup(self) -> None:
        if self.session:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self.session.close)
            self.session = None
        self.logger.info("Telegram scraper cleaned up")

    def _load_channels(self) -> List[Dict[str, str]]:
        import json
        if not self.scraper_cfg.channels_file.exists():
            self.logger.warning(f"Channels file not found: {self.scraper_cfg.channels_file}")
            return []
        try:
            data = json.loads(self.scraper_cfg.channels_file.read_text(encoding='utf-8'))
            channels: List[Dict[str, str]] = []
            for item in data:
                name = (item.get('name') or '').strip('@').strip()
                if not name:
                    continue
                title = item.get('title') or name
                url = item.get('url') or f"https://t.me/{name}"
                channels.append({'name': name, 'title': title, 'url': url})
            return channels
        except Exception as e:
            self.logger.error(f"Failed to read channels file: {e}")
            return []

    @retry_with_backoff(config=RetryConfig(max_attempts=3, base_delay=1.0))
    async def get_categories(self) -> List[Dict]:
        channels = self._load_channels()
        if self.scraper_cfg.max_channels:
            channels = channels[: self.scraper_cfg.max_channels]
        self.logger.info(f"Loaded {len(channels)} Telegram channels")
        return channels

    def _fetch_channel_html_sync(self, channel: str) -> Optional[str]:
        if not self.session:
            self.session = requests.Session()
        url = f"https://t.me/s/{channel}"
        resp = self.session.get(url, timeout=30)
        if resp.status_code != 200:
            raise RuntimeError(f"Failed to fetch channel page {url}: {resp.status_code}")
        return resp.text

    def _parse_channel_messages(self, html: str, channel: str) -> List[Dict]:
        soup = BeautifulSoup(html, 'lxml')
        items: List[Dict] = []
        for msg in soup.select('div.tgme_widget_message_wrap'):
            try:
                root = msg.select_one('div.tgme_widget_message')
                if not root:
                    continue
                data_post = root.get('data-post')
                if not data_post or '/' not in data_post:
                    continue
                handle, msg_id = data_post.split('/', 1)
                url = f"https://t.me/{handle}/{msg_id}"
                text_node = root.select_one('.tgme_widget_message_text')
                text = clean_text(text_node.get_text("\n")) if text_node else None
                if not text:
                    continue
                title = text.split('\n', 1)[0]
                if not title or len(title.strip()) < 3:
                    title = text[:80]
                time_tag = root.select_one('time')
                date_str = time_tag.get('datetime') if time_tag else None
                img = root.select_one('a.tgme_widget_message_photo_wrap img, .tgme_widget_message_photo img')
                image = img.get('src') if img else None
                price = extract_price(text) if text else None
                items.append({
                    'title': title.strip()[:500],
                    'url': url,
                    'category': channel,
                    'description': text[:2000] if text else None,
                    'date': date_str,
                    'price': price,
                    'venue': None,
                    'image': image,
                })
            except Exception:
                continue
        return items

    @retry_with_backoff(config=RetryConfig(max_attempts=3, base_delay=1.0))
    async def scrape_category(self, category: Dict) -> AsyncIterator[EventCreate]:
        channel = category['name']
        self.logger.info(f"Scraping Telegram channel: {channel}")
        loop = asyncio.get_event_loop()
        html = await loop.run_in_executor(None, self._fetch_channel_html_sync, channel)
        messages = await loop.run_in_executor(None, self._parse_channel_messages, html, channel)
        if not messages:
            return
        count = 0
        for item in messages:
            try:
                event = EventCreate(
                    title=item['title'],
                    url=item['url'],
                    category=channel,
                    description=item.get('description'),
                    date=item.get('date'),
                    price=item.get('price'),
                    venue=item.get('venue'),
                    image=item.get('image'),
                )
                yield event
                count += 1
                if self.scraper_cfg.max_messages_per_channel and count >= self.scraper_cfg.max_messages_per_channel:
                    break
            except Exception:
                continue

    async def scrape_event_details(self, event_url: str) -> Optional[Dict]:
        return None
