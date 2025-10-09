#!/usr/bin/env python3
"""
Run Telegram channels scraper in console mode.

Reads channels from `config/telegram_channels.json` (override via env TELEGRAM_CHANNELS_FILE).
Prints a few events per channel.
"""

import asyncio
import sys
from pathlib import Path
import logging

# Add src to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT / 'src'))

from src.scrapers import ScraperFactory
from src.config import config
from src.utils.logging import setup_logging


async def main():
    setup_logging(level="INFO", json_logs=False)
    logger = logging.getLogger(__name__)

    logger.info("=" * 60)
    logger.info("🚀 Запуск парсера Telegram каналов")
    logger.info("=" * 60)

    # Build scraper config
    channels_file = str(config.telegram.channels_file)
    scraper_config = {
        'channels_file': channels_file,
        'browser_user_agent': config.browser.user_agent,
        'max_channels': 5,
        'max_messages_per_channel': 10,
    }

    logger.info("⚙️  Конфигурация:")
    logger.info(f"   Файл каналов: {channels_file}")
    logger.info(f"   Макс. каналов: {scraper_config['max_channels']}")
    logger.info(f"   Макс. сообщений на канал: {scraper_config['max_messages_per_channel']}")

    scraper = None
    try:
        scraper = ScraperFactory.create_scraper('telegram', scraper_config)
        await scraper.initialize()

        logger.info("\n📂 Загрузка списка каналов...")
        categories = await scraper.get_categories()
        if not categories:
            logger.warning("⚠️  Каналы не найдены")
            return

        logger.info(f"✅ Найдено каналов: {len(categories)}")
        for i, cat in enumerate(categories, 1):
            logger.info(f"   {i}. {cat.get('title', cat.get('name'))}")

        # Scrape first channel as a demo
        first = categories[0]
        logger.info(f"\n🔍 Парсинг канала: {first.get('title', first.get('name'))}")
        events = []
        async for ev in scraper.scrape_category(first):
            events.append(ev)
            if len(events) >= 5:
                break

        logger.info(f"✅ Найдено событий: {len(events)}")
        for i, event in enumerate(events, 1):
            logger.info(f"\n   Событие {i}:")
            logger.info(f"      Название: {event.title}")
            logger.info(f"      URL: {event.url}")
            if event.date:
                logger.info(f"      Дата: {event.date}")
            if event.price:
                logger.info(f"      Цена: {event.price}")
            if event.image:
                logger.info(f"      Картинка: {event.image}")

        logger.info("\n" + "=" * 60)
        logger.info("✅ ПАРСИНГ ТЕЛЕГРАМ УСПЕШНО ЗАВЕРШЕН")
        logger.info("=" * 60)

    except KeyboardInterrupt:
        logger.info("\n⚠️  Остановлено пользователем")
    except Exception as e:
        logger.error(f"❌ Ошибка: {e}", exc_info=True)
    finally:
        if scraper:
            await scraper.cleanup()


if __name__ == "__main__":
    asyncio.run(main())

