# Afisha Parser - Production Architecture

This document outlines the architecture of the Yandex Afisha parser built with modern Python best practices for production-ready web scraping.

## 🏗️ Architecture Overview

The parser follows a clean, modular architecture with clear separation of concerns:

```
afisha-parser/
├── src/                    # Core application code
│   ├── models/            # Pydantic v2 data models
│   │   ├── event.py      # Event data models with validation
│   │   ├── category.py   # Category models
│   │   └── session.py    # Scraping session tracking
│   ├── services/         # Business logic layer
│   │   ├── event_service.py          # Main orchestration service
│   │   ├── data_processing_service.py # Data cleaning & validation
│   │   ├── storage_service.py        # Database operations
│   │   └── captcha_service.py        # CAPTCHA handling
│   ├── scrapers/         # Web scraping implementations
│   │   ├── base.py                   # Abstract base scraper (AfishaScraper)
│   │   ├── afisha/                   # Yandex Afisha scrapers
│   │   │   └── selenium.py           # Selenium + undetected-chromedriver
│   │   ├── telegram/                 # Telegram scrapers
│   │   │   └── web.py                # Public channel parser via t.me/s/<channel>
│   │   └── factory.py                # Scraper factory pattern
│   ├── database/         # Database layer
│   │   ├── connection.py        # MongoDB connection & pooling
│   │   └── __init__.py          # Database exports
│   ├── utils/            # Utility modules
│   │   ├── logging.py          # Structlog + Rich structured logging
│   │   ├── retry.py            # Retry mechanisms with tenacity
│   │   ├── rate_limiter.py     # Token bucket rate limiting
│   │   ├── text_processing.py  # Text cleaning utilities
│   │   ├── url_utils.py        # URL processing
│   │   └── validators.py       # Data validation
│   ├── exceptions/       # Custom exception hierarchy
│   │   ├── scraper_exceptions.py
│   │   ├── database_exceptions.py
│   │   ├── service_exceptions.py
│   │   └── scraping.py         # Compatibility layer
│   └── config.py         # Pydantic Settings configuration
├── tests/                # Test fixtures and unit tests
├── utils/                # Utility scripts (view_data.py)
├── logs/                 # Application logs
├── run_parser.py         # Production launcher (headless mode)
├── run_visual.py         # Visual debugging launcher (browser visible)
├── docker-compose.yml    # MongoDB Docker setup
├── Dockerfile            # Parser containerization
├── requirements.txt      # Python dependencies
└── .env                  # Environment configuration
```

## 🚀 Key Features

### 1. **Modern Architecture Patterns**

- **Service Layer**: Clean separation of business logic
- **Factory Pattern**: Flexible scraper creation (Selenium, future: Playwright)
- **Multi-source**: Separate subpackages per source (Afisha, Telegram)
- **Abstract Base Classes**: Extensible scraper interface
- **Async/Await**: Fully asynchronous database operations with Motor
- **Dependency Injection**: Configurable components

### 2. **Performance Optimizations**

- **Async MongoDB**: Non-blocking database operations with Motor 3.7+
- **Connection Pooling**: Efficient MongoDB connection management
- **Token Bucket Rate Limiting**: Adaptive rate control
- **Batch Processing**: Optimized bulk database inserts
- **Resource Cleanup**: Proper lifecycle management

### 3. **Data Validation & Type Safety**

- **Pydantic v2**: Runtime data validation with modern field validators
- **Type Hints**: Strong typing throughout codebase
- **Data Sanitization**: BeautifulSoup HTML cleaning
- **URL Validation**: HttpUrl type for URL fields
- **ObjectId Handling**: Custom validators for MongoDB ObjectId

### 4. **Error Handling & Reliability**

- **Custom Exception Hierarchy**: Specific exception types (ScraperException, DatabaseException, ServiceException)
- **Retry Logic**: Tenacity-based exponential backoff with jitter
- **SSL Workarounds**: Certificate verification handling for ChromeDriver
- **Graceful Degradation**: Continue processing despite partial failures
- **Error Logging**: Structured error tracking with context

### 5. **Monitoring & Observability**

- **Structured Logging**: Structlog 25.4+ with Rich console output
- **Session Tracking**: Comprehensive scraping session management
- **Performance Metrics**: Real-time statistics (events/sec, success rate)
- **Debug Screenshots**: Automatic failure documentation
- **Progress Bars**: Rich-based progress visualization

### 6. **Configuration Management**

- **Pydantic Settings**: Type-safe configuration with pydantic-settings 2.11+
- **Environment Variables**: .env file support with python-dotenv
- **Docker Support**: MongoDB 7.0 containerization
- **Multiple Environments**: .env, .env.docker, .env.example
- **Validation**: Configuration validation at startup

## 📊 Technology Stack

| Component | Technology | Version | Purpose |
|-----------|-----------|---------|---------|
| **Python** | Python | 3.13+ | Core runtime |
| **Web Scraping** | Selenium | 4.20+ | Browser automation |
| | undetected-chromedriver | 3.5.5+ | Anti-detection |
| | BeautifulSoup4 | 4.12+ | HTML parsing |
| **Database** | MongoDB | 7.0 | Data storage |
| | Motor | 3.7+ | Async MongoDB driver |
| | PyMongo | 4.8+ | Sync MongoDB driver |
| **Validation** | Pydantic | 2.12+ | Data validation |
| | pydantic-settings | 2.11+ | Config management |
| **Logging** | structlog | 25.4+ | Structured logging |
| | Rich | 14.1+ | Terminal output |
| **Utilities** | tenacity | 9.1+ | Retry logic |
| | python-dotenv | 1.0+ | Environment config |
| | certifi | 2025.10+ | SSL certificates |

## 🛡️ Reliability Features

### Rate Limiting

- Token bucket algorithm implementation
- Configurable requests per second
- Automatic throttling on rate limit detection
- Per-domain rate limiting

### CAPTCHA Handling

- Automatic CAPTCHA detection via page analysis
- Interactive terminal prompts for manual solving
- Session state preservation
- Retry logic after CAPTCHA resolution

### Data Integrity

- Duplicate detection by event URL
- Pydantic v2 validation before storage
- MongoDB unique indexes
- Atomic upsert operations

### Error Recovery

- Tenacity-based retry with exponential backoff
- Maximum retry attempts configuration
- Graceful degradation on persistent failures
- Session state preservation across retries

## 🔧 Development Experience

### Code Quality

- **Type Hints**: Comprehensive type annotations
- **Docstrings**: Google-style documentation
- **Modular Design**: Clear separation of concerns
- **Async-First**: Fully asynchronous architecture

### Testing Infrastructure

- **Test Directory**: Organized tests/ folder structure
- **Fixtures**: Sample HTML/data for testing
- **Unit Tests**: Component-level testing
- **Integration Tests**: End-to-end validation

### Debugging & Monitoring

- **Structured Logging**: JSON-formatted logs with structlog
- **Rich Console**: Colored terminal output with progress bars
- **Statistics**: Real-time scraping metrics
- **Error Context**: Detailed exception information

## 🚦 Usage Examples

### Running the Parser

**Headless Mode (Production):**

```bash
# Test mode: 2 categories, 10 events each
python run_parser.py test

# Medium mode: All categories, 50 events each
python run_parser.py medium

# Full mode: All categories, all events
python run_parser.py full
```

**Visual Debug Mode:**

```bash
# Run with browser visible for debugging
python run_visual.py
```

**Production Runner (with source selector):**

```bash
# Afisha (Yandex)
python run_parser.py test --source=afisha

# Telegram (public web)
python run_parser.py medium --source=telegram
```
**Telegram Channels (Web Summary Pages):**

```bash
# 1) Prepare channel list (create from example)
mkdir -p configs/telegram
cp configs/telegram/channels.example.json configs/telegram/channels.json

# 2) Run Telegram scraper (prints sample events)
python run_telegram.py

# To override channels file via env
TELEGRAM_CHANNELS_FILE=configs/telegram/custom_channels.json python run_telegram.py
```

### Docker Setup

```bash
# Start MongoDB
docker-compose up -d

# Verify MongoDB is running
docker ps | grep afisha_mongodb

# View logs
docker-compose logs -f mongodb
```

### Programmatic Usage

```python
from src.scrapers import ScraperFactory
from src.database import AsyncDatabaseConnection
from src.config import config

async def main():
    # Create Afisha (Yandex) scraper
    scraper = ScraperFactory.create_scraper('selenium', {
        'base_url': 'https://afisha.yandex.ru',
        'headless': True
    })
    
    # Initialize
    await scraper.initialize()
    
    # Get categories
    categories = await scraper.get_categories()
    
    # Scrape events
    async for event in scraper.scrape_category(categories[0]):
        print(f"Found: {event.title}")
    
    # Cleanup
    await scraper.cleanup()

    # Create Telegram scraper
    tg = ScraperFactory.create_scraper('telegram', {
        'channels_file': 'config/telegram_channels.json',
        'max_channels': 3,
        'max_messages_per_channel': 10,
    })
    await tg.initialize()
    channels = await tg.get_categories()
    async for ev in tg.scrape_category(channels[0]):
        print(ev.title)
    await tg.cleanup()
```

## 📝 Configuration

### Environment Variables

Required variables in `.env`:

```bash
# MongoDB Configuration
MONGODB_URI=mongodb://admin:password123@localhost:27017
MONGODB_DB_NAME=afisha_events
MONGODB_COLLECTION_NAME=events

# Scraping Configuration (Afisha)
BASE_URL=https://afisha.yandex.ru
HEADLESS_BROWSER=true
MAX_RETRIES=3
RATE_LIMIT_REQUESTS_PER_SECOND=2

# Logging
LOG_LEVEL=INFO
LOG_JSON=false

# Telegram (web summary)
TELEGRAM_CHANNELS_FILE=config/telegram_channels.json
```

### Pydantic Settings

Configuration is managed through `src/config.py` using Pydantic Settings v2:

- Type-safe configuration
- Automatic validation
- Environment variable loading
- Default values
- Nested configuration support

## 🐛 Known Issues & Solutions

### ChromeDriver SSL Certificate Errors

**Issue**: SSL verification failures when downloading ChromeDriver

**Solution**: Implemented SSL context workaround in `yandex_afisha_scraper.py`:

```python
ssl._create_unverified_context = ssl._create_unverified_context
```

### HttpUrl JSON Serialization

**Issue**: Pydantic HttpUrl objects not JSON serializable in structured logs

**Solution**: Convert to string before logging:

```python
logger.info("Message", url=str(config['base_url']))
```

### Browser Window Closing Unexpectedly

**Issue**: NoSuchWindowException during scraping

**Solution**: Added proper window state checks and retry logic

## 🎯 Future Enhancements

- [ ] Playwright implementation as alternative scraper
- [ ] GraphQL API for data access
- [ ] Real-time event change detection
- [ ] Machine learning for event categorization
- [ ] Distributed scraping with Celery
- [ ] Advanced caching with Redis
- [ ] Kubernetes deployment manifests
- [ ] CI/CD pipeline with GitHub Actions
- [ ] Monitoring with Prometheus/Grafana

## 📈 Performance Metrics

The parser tracks comprehensive metrics:

- **Throughput**: Events processed per second
- **Success Rate**: Percentage of successful scrapes
- **Error Distribution**: Types and frequency of errors
- **Category Coverage**: Number of categories processed
- **Database Operations**: Insert/update statistics
- **Session Duration**: Total scraping time

## 🤝 Contributing

When contributing to this project:

1. Follow PEP 8 style guidelines
2. Add type hints to all functions
3. Write Google-style docstrings
4. Include unit tests for new features
5. Update this documentation as needed

## 📄 License

This project is for educational and research purposes. Please respect Yandex.Afisha's terms of service and robots.txt.

---

**Last Updated**: October 2025  
**Python Version**: 3.13+  
**Status**: Production Ready ✅
# Per-scraper configuration files

In addition to environment variables, each scraper can read its own config files:

- Afisha (Yandex) scraper: optional `configs/afisha/scraper.json` (merged with runtime config)

Example (`configs/afisha/scraper.json`):

```json
{
  "base_url": "https://afisha.yandex.ru/moscow",
  "user_agent": "Mozilla/5.0 ... Chrome/130.0.0.0 Safari/537.36",
  "headless": true,
  "max_categories": 6,
  "parse_selections": true,
  "parse_event_details": false,
  "max_selections_per_category": 5,
  "max_events_for_details": 10
}
```

- Telegram channels (web): required list at `configs/telegram/channels.json` (use the provided example).
