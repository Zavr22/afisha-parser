#!/usr/bin/env python3
"""
Yandex Afisha Parser - Production Ready Launcher

Полнофункциональный запуск парсера с:
- Проверкой зависимостей
- Сохранением в MongoDB
- Обработкой CAPTCHA
- Детальной статистикой
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional

# Добавляем src в path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT / 'src'))

from src.scrapers import ScraperFactory, AfishaScraper
from src.database import AsyncDatabaseConnection, close_connection_pool
from src.models.event import Event, EventCreate
from src.utils.logging import setup_logging, get_logger
from src.config import config



class AfishaParserRunner:
    """Класс для управления процессом парсинга."""
    
    def __init__(self):
        self.logger = None
        self.db_connection = None
        self.scraper = None
        self.start_time = None
        self.stats = {
            'total_events': 0,
            'new_events': 0,
            'updated_events': 0,
            'categories_processed': 0,
            'errors': 0
        }
    
    async def initialize(self):
        """Инициализация компонентов."""
        # Настройка логирования
        setup_logging(level="INFO", json_logs=False)
        self.logger = get_logger(self.__class__.__name__)
        
        self.logger.info("=" * 60)
        self.logger.info("🚀 Инициализация парсера Yandex Afisha")
        self.logger.info("=" * 60)
        
        # Подключение к БД
        try:
            self.db_connection = AsyncDatabaseConnection()
            await self.db_connection.connect()
            self.logger.info("✅ Подключение к MongoDB установлено")
            
            # Проверка связи с БД
            await self.db_connection.database.command("ping")
            self.logger.info("✅ MongoDB доступна и отвечает")
            
        except Exception as e:
            self.logger.error(f"❌ Не удалось подключиться к MongoDB: {e}")
            self.logger.error("💡 Убедитесь, что MongoDB запущена:")
            self.logger.error("   docker-compose up -d mongodb")
            raise
    
    async def save_events_to_db(self, events: List[EventCreate]) -> Dict[str, int]:
        """Сохранение событий в базу данных."""
        if not events:
            return {'new': 0, 'updated': 0}
        
        db = self.db_connection.database
        new_count = 0
        updated_count = 0
        
        for event in events:
            try:
                event_dict = event.dict()
                event_dict['created_at'] = datetime.utcnow()
                event_dict['updated_at'] = datetime.utcnow()
                
                # Проверка существования
                existing = await db.events.find_one({"url": event.url})
                
                if existing:
                    # Обновляем существующее
                    await db.events.update_one(
                        {"url": event.url},
                        {"$set": {**event_dict, "updated_at": datetime.utcnow()}}
                    )
                    updated_count += 1
                else:
                    # Добавляем новое
                    await db.events.insert_one(event_dict)
                    new_count += 1
                    
            except Exception as e:
                self.logger.warning(f"Не удалось сохранить событие: {e}")
                self.stats['errors'] += 1
                continue
        
        return {'new': new_count, 'updated': updated_count}
    
    async def parse_categories(self, 
                               max_categories: Optional[int] = None,
                               max_events_per_category: Optional[int] = None,
                               source: str = 'afisha'):
        """Парсинг категорий и событий."""
        self.start_time = datetime.now()
        
        # Конфигурация скрапера по источнику
        if source == 'telegram':
            scraper_type = 'telegram'
            scraper_config = {
                'channels_file': str(config.telegram.channels_file),
                'browser_user_agent': config.browser.user_agent,
                'max_channels': max_categories or config.scraping.max_categories,
                'max_messages_per_channel': max_events_per_category or 50,
            }
            self.logger.info("⚙️  Источник: Telegram (web)")
            self.logger.info(f"   Файл каналов: {scraper_config['channels_file']}")
            self.logger.info(f"   Макс. каналов: {scraper_config['max_channels']}")
            self.logger.info(f"   Макс. сообщений на канал: {scraper_config['max_messages_per_channel']}")
        else:
            scraper_type = 'selenium'
            scraper_config = {
                'base_url': config.scraping.base_url,
                'user_agent': config.browser.user_agent,
                'headless': config.browser.headless,
                'max_categories': max_categories or config.scraping.max_categories,
                'parse_selections': False,  # Упрощаем для надежности
                'parse_event_details': False
            }
            self.logger.info("⚙️  Источник: Afisha (Yandex)")
            self.logger.info(f"   URL: {str(scraper_config['base_url'])}")
            self.logger.info(f"   Headless: {scraper_config['headless']}")
            self.logger.info(f"   Макс. категорий: {scraper_config['max_categories']}")
        
        try:
            # Создание и инициализация скрапера
            self.logger.info("\n🕷️  Создание скрапера...")
            self.scraper = ScraperFactory.create_scraper(scraper_type, scraper_config)
            
            self.logger.info("🔌 Инициализация скрапера...")
            await self.scraper.initialize()
            self.logger.info("✅ Скрапер готов к работе")
            
            # Получение категорий
            self.logger.info("\n📂 Получение списка категорий...")
            categories = await self.scraper.get_categories()
            
            if not categories:
                self.logger.warning("⚠️  Категории не найдены!")
                return False
            
            self.logger.info(f"✅ Найдено {len(categories)} категорий")
            
            # Ограничение количества категорий
            if max_categories and len(categories) > max_categories:
                categories = categories[:max_categories]
                self.logger.info(f"📌 Ограничено до {max_categories} категорий")
            
            # Парсинг каждой категории
            for idx, category in enumerate(categories, 1):
                self.logger.info("")
                self.logger.info("=" * 60)
                self.logger.info(f"📁 Категория {idx}/{len(categories)}: {category['title']}")
                self.logger.info("=" * 60)
                
                category_events = []
                event_count = 0
                
                try:
                    async for event in self.scraper.scrape_category(category):
                        event_count += 1
                        category_events.append(event)
                        
                        # Показываем прогресс каждые 5 событий
                        if event_count % 5 == 0:
                            self.logger.info(f"   📊 Собрано {event_count} событий...")
                        
                        # Ограничение событий на категорию
                        if max_events_per_category and event_count >= max_events_per_category:
                            self.logger.info(f"   ⏸️  Достигнут лимит в {max_events_per_category} событий")
                            break
                    
                    # Сохранение в БД
                    if category_events:
                        self.logger.info(f"\n💾 Сохранение {len(category_events)} событий в БД...")
                        save_result = await self.save_events_to_db(category_events)
                        
                        self.stats['total_events'] += len(category_events)
                        self.stats['new_events'] += save_result['new']
                        self.stats['updated_events'] += save_result['updated']
                        
                        self.logger.info(f"✅ Сохранено: {save_result['new']} новых, "
                                       f"{save_result['updated']} обновлено")
                    else:
                        self.logger.warning(f"⚠️  Не найдено событий в категории {category['name']}")
                    
                    self.stats['categories_processed'] += 1
                    
                except Exception as e:
                    self.logger.error(f"❌ Ошибка при парсинге категории {category['name']}: {e}")
                    self.stats['errors'] += 1
                    continue
            
            return True
            
        except KeyboardInterrupt:
            self.logger.warning("\n⚠️  Парсинг прерван пользователем")
            return False
            
        except Exception as e:
            self.logger.error(f"\n❌ Критическая ошибка: {e}", exc_info=True)
            return False
    
    async def cleanup(self):
        """Очистка ресурсов."""
        self.logger.info("\n🧹 Очистка ресурсов...")
        
        try:
            if self.scraper:
                await self.scraper.cleanup()
                self.logger.info("✅ Скрапер остановлен")
        except Exception as e:
            self.logger.error(f"Ошибка при остановке скрапера: {e}")
        
        try:
            if self.db_connection:
                await self.db_connection.disconnect()
                self.logger.info("✅ Соединение с БД закрыто")
        except Exception as e:
            self.logger.error(f"Ошибка при закрытии БД: {e}")
        
        try:
            await close_connection_pool()
        except Exception as e:
            self.logger.error(f"Ошибка при закрытии пула соединений: {e}")
    
    def print_summary(self):
        """Вывод итоговой статистики."""
        if not self.start_time:
            return
        
        elapsed = (datetime.now() - self.start_time).total_seconds()
        
        self.logger.info("")
        self.logger.info("=" * 60)
        self.logger.info("📊 ИТОГОВАЯ СТАТИСТИКА")
        self.logger.info("=" * 60)
        self.logger.info(f"⏱️  Время выполнения: {elapsed:.1f}с ({elapsed/60:.1f} мин)")
        self.logger.info(f"📁 Категорий обработано: {self.stats['categories_processed']}")
        self.logger.info(f"📋 Всего событий найдено: {self.stats['total_events']}")
        self.logger.info(f"✨ Новых событий: {self.stats['new_events']}")
        self.logger.info(f"🔄 Обновлено событий: {self.stats['updated_events']}")
        
        if self.stats['errors'] > 0:
            self.logger.info(f"⚠️  Ошибок: {self.stats['errors']}")
        
        if elapsed > 0 and self.stats['total_events'] > 0:
            rate = self.stats['total_events'] / elapsed
            self.logger.info(f"📈 Скорость: {rate:.2f} событий/сек")
        
        self.logger.info("=" * 60)


async def run_parser(max_categories: Optional[int] = None, 
                     max_events: Optional[int] = None,
                     source: str = 'afisha'):
    """Главная функция запуска парсера."""
    runner = AfishaParserRunner()
    
    try:
        # Инициализация
        await runner.initialize()
        
        # Парсинг
        success = await runner.parse_categories(
            max_categories=max_categories,
            max_events_per_category=max_events,
            source=source,
        )
        
        return success
        
    finally:
        # Очистка всегда выполняется
        await runner.cleanup()
        runner.print_summary()


def main():
    """Главная функция - точка входа."""
    print("\n� Режим работы:")
    print("   1. Быстрый тест (2 категории, 10 событий каждая)")
    print("   2. Средний (все категории, 50 событий каждая)")
    print("   3. Полный (все категории, все события)")
    print()
    
    # Простой выбор режима через аргументы командной строки
    max_categories = None
    max_events = None
    source = 'afisha'  # afisha|telegram
    
    # Разбор аргументов: [mode] [--source=afisha|telegram]
    args = sys.argv[1:]
    mode = args[0] if args else None
    if mode:
        if mode == "test" or mode == "1":
            max_categories = 2
            max_events = 10
            print("🧪 Режим: ТЕСТ")
        elif mode == "medium" or mode == "2":
            max_categories = None  # все
            max_events = 50
            print("📊 Режим: СРЕДНИЙ")
        elif mode == "full" or mode == "3":
            max_categories = None
            max_events = None
            print("� Режим: ПОЛНЫЙ")
        else:
            # Может быть сразу флаг --source без режима
            mode = None
            args = sys.argv[1:]
    else:
        # По умолчанию - тест
        max_categories = 2
        max_events = 10
        print("🧪 Режим: ТЕСТ (по умолчанию)")
        print("💡 Используйте аргументы: python run_parser.py [test|medium|full] [--source=afisha|telegram]")

    # Обработка флагов вида --source=telegram
    for arg in args[1:] if mode else args:
        if arg.startswith("--source="):
            val = arg.split("=", 1)[1].strip().lower()
            if val in ("afisha", "telegram"):
                source = val
            else:
                print(f"❌ Неизвестный источник: {val}")
                print("Допустимо: afisha, telegram")
                sys.exit(1)
    
    print()
    print("=" * 60)
    print("⏳ Запуск парсера...")
    print("=" * 60)
    
    try:
        success = asyncio.run(run_parser(
            max_categories=max_categories,
            max_events=max_events,
            source=source,
        ))
        
        if success:
            print("\n" + "=" * 60)
            print("🎉 ПАРСИНГ ЗАВЕРШЕН УСПЕШНО!")
            print("=" * 60)
            print("\n📊 Просмотр данных:")
            print("   python utils/view_data.py           - интерактивный просмотр")
            print("   python utils/quick_stats.py         - быстрая статистика")
            print("\n🔍 Поиск:")
            print("   python utils/view_data.py search 'театр'")
            print("\n📈 Статистика категорий:")
            print("   python utils/view_data.py categories")
        else:
            print("\n" + "=" * 60)
            print("❌ ПАРСИНГ ЗАВЕРШЕН С ОШИБКАМИ")
            print("=" * 60)
            print("\n💡 Проверьте:")
            print("   1. MongoDB запущена: docker-compose up -d mongodb")
            print("   2. Установлены зависимости: pip install -r requirements.txt")
            print("   3. Логи выше для деталей ошибки")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n\n" + "=" * 60)
        print("👋 Парсинг прерван пользователем")
        print("=" * 60)
        sys.exit(0)
        
    except Exception as e:
        print("\n\n" + "=" * 60)
        print(f"💥 КРИТИЧЕСКАЯ ОШИБКА: {e}")
        print("=" * 60)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
