#!/usr/bin/env python3
"""
Запуск парсера с видимым браузером для отладки
"""

import asyncio
import sys
from pathlib import Path

# Добавляем src в path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT / 'src'))

from src.scrapers import ScraperFactory
from src.config import config
from src.utils.logging import setup_logging
import logging


async def main():
    """Запуск парсера с видимым браузером."""
    # Настройка логирования
    setup_logging(config.logging.level, config.logging.log_dir)
    logger = logging.getLogger(__name__)
    
    logger.info("=" * 60)
    logger.info("🚀 Запуск парсера Yandex Afisha (ВИДИМЫЙ БРАУЗЕР)")
    logger.info("=" * 60)
    
    # Конфигурация скрапера
    base_url_str = 'https://afisha.yandex.ru/moscow'
    scraper_config = {
        'base_url': base_url_str,
        'user_agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'headless': False,  # 👀 ВИДИМЫЙ БРАУЗЕР!
        'max_categories': 2,
        'parse_selections': False,
        'parse_event_details': False
    }
    
    logger.info(f"⚙️  Конфигурация:")
    logger.info(f"   URL: {base_url_str}")
    logger.info(f"   Headless: {scraper_config['headless']}")
    logger.info(f"   Макс. категорий: {scraper_config['max_categories']}")
    
    scraper = None
    try:
        # Создание скрапера
        logger.info("\n🕷️  Создание скрапера...")
        scraper = ScraperFactory.create_scraper('selenium', scraper_config)
        
        # Инициализация браузера
        logger.info("🔌 Запуск Chrome (видимый режим)...")
        await scraper.initialize()
        logger.info("✅ Браузер открыт! Смотрите окно браузера")
        
        # Получение категорий
        logger.info("\n📂 Получение списка категорий...")
        categories = await scraper.get_categories()
        
        if not categories:
            logger.warning("⚠️  Категории не найдены")
            return
        
        logger.info(f"✅ Найдено категорий: {len(categories)}")
        
        # Показываем категории
        for i, cat in enumerate(categories[:scraper_config['max_categories']], 1):
            logger.info(f"   {i}. {cat.get('name', 'Без названия')}")
        
        # Парсим первую категорию для примера
        if categories:
            first_cat = categories[0]
            logger.info(f"\n🔍 Парсинг первой категории: {first_cat.get('name', 'N/A')}")
            
            events = await scraper.get_events(
                category_url=first_cat.get('url'),
                max_events=5
            )
            
            logger.info(f"✅ Найдено событий: {len(events)}")
            
            for i, event in enumerate(events, 1):
                logger.info(f"\n   Событие {i}:")
                logger.info(f"      Название: {event.title}")
                logger.info(f"      URL: {event.url}")
                if event.date:
                    logger.info(f"      Дата: {event.date}")
                if event.price:
                    logger.info(f"      Цена: {event.price}")
                if getattr(event, 'image', None):
                    logger.info(f"      Картинка: {event.image}")
        
        logger.info("\n" + "=" * 60)
        logger.info("✅ ПАРСИНГ УСПЕШНО ЗАВЕРШЕН")
        logger.info("=" * 60)
        
        # Даем время посмотреть на браузер
        logger.info("\n⏳ Браузер будет открыт еще 10 секунд...")
        await asyncio.sleep(10)
        
    except KeyboardInterrupt:
        logger.info("\n⚠️  Остановлено пользователем")
    except Exception as e:
        logger.error(f"❌ Ошибка: {e}", exc_info=True)
    finally:
        if scraper:
            logger.info("🧹 Закрытие браузера...")
            await scraper.cleanup()
            logger.info("✅ Браузер закрыт")


if __name__ == "__main__":
    asyncio.run(main())
