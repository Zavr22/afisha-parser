# 🎭 Yandex Afisha Parser v2.0

A modern, high-performance parser for events from Yandex.Afisha, built with an improved architecture, asynchronous operations, and comprehensive monitoring.

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![MongoDB](https://img.shields.io/badge/MongoDB-7.0-green.svg)](https://www.mongodb.com/)
[![Docker](https://img.shields.io/badge/Docker-supported-blue.svg)](https://www.docker.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## ✨ Key Features in v2.0

- 🏗️ **Modular Architecture**: Built with a service layer and dependency injection.
- ⚡ **Async Operations**: 3x performance boost with asynchronous operations.
- 🛡️ **Intelligent Retries**: Smart retry mechanism with exponential backoff.
- 📊 **Structured Logging**: Rich and structured logging for better monitoring.
- 🔒 **Type-Safe Configuration**: Pydantic-based configuration ensures type safety.
- 📈 **Real-time Monitoring**: Health checks and real-time monitoring capabilities.
- 🎯 **Advanced Rate Limiting**: Burst protection and adaptive rate limiting.
- 🧼 **Comprehensive Data Validation**: Ensures data is clean and sanitized.

## 📋 Requirements

- **Python 3.9+** with async support
- **Docker** and **Docker Compose**
- **Chrome/Chromium** for web scraping
- **4GB RAM** (recommended for production)

## 🚀 Quick Start

### Local Setup

1.  **Clone the repository:**
    ```bash
    git clone <repository-url>
    cd afisha-parser
    ```

2.  **Set up the environment:**
    ```bash
    cp .env.example .env
    # Edit the .env file with your configuration
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Start MongoDB:**
    ```bash
    docker-compose up mongodb -d
    ```

5.  **Run the parser:**
    - **Visual Mode** (for debugging, with a visible browser):
      ```bash
      python run_visual.py
      ```
    - **Production Mode** (headless, saves to MongoDB):
      ```bash
      python run_parser.py full
      ```

### Docker Deployment (Recommended)

1.  **Start all services:**
    ```bash
    docker-compose up -d
    ```

2.  **View logs:**
    ```bash
    docker-compose logs -f parser
    ```

3.  **Check service status:**
    ```bash
    docker-compose ps
    ```

### Running the Telegram Scraper

The parser can also scrape events from public Telegram channels.

1.  **Prepare the channel list:**
    ```bash
    mkdir -p configs/telegram
    cp configs/telegram/channels.example.json configs/telegram/channels.json
    # Edit channels.json to add the channels you want to scrape
    ```

2.  **Run the Telegram scraper in demo mode:**
    This will print a few sample events to the console.
    ```bash
    python run_telegram.py
    ```

3.  **Run a full Telegram scrape and save to the database:**
    Use the main parser script with the `--source=telegram` flag.
    ```bash
    python run_parser.py test --source=telegram
    python run_parser.py medium --source=telegram
    python run_parser.py full --source=telegram
    ```

## 🎯 Parser Capabilities

### Scraped Event Categories

The parser automatically handles all available event categories:

1.  🎬 **Cinema**: Premieres, showtimes, reviews
2.  🎵 **Concerts**: Classical, rock, pop, jazz
3.  🎭 **Theater**: Plays, musicals, ballet
4.  🎤 **Stand-up**: Comedy shows
5.  🖼️ **Exhibitions**: Art galleries, museums
6.  👶 **For Kids**: Family-friendly events
7.  ⚽ **Sports**: Matches, competitions

### Collected Data

For each event, the following data is extracted:

- ✅ **Title**: Full and short titles
- 🔗 **URL**: Link to the event page
- 📝 **Description**: Short and detailed descriptions
- 📅 **Date and Time**: Support for multiple sessions
- 📍 **Venue**: Address and name of the location
- 💰 **Price**: Price range, including free events
- 🖼️ **Images**: Posters and photos
- 🏷️ **Category**: Automatic classification
- ⏰ **Schedule**: Detailed session schedule

## ⚙️ Configuration

The project uses a type-safe configuration system powered by Pydantic.

### Environment Files

-   **`.env.example`**: A template with all available settings.
-   **`.env`**: For local development (git-ignored).
-   **`.env.docker`**: For production configuration when using Docker.

### Main Configuration Sections

```bash
# Application
ENVIRONMENT=development
DEBUG=true
APP_VERSION=2.0.0

# Database (MongoDB)
MONGO_HOST=localhost
MONGO_USERNAME=admin
MONGO_PASSWORD=password123
MONGO_MAX_POOL_SIZE=10

# Browser
HEADLESS=true
USER_AGENT=Chrome/130.0.0.0
WINDOW_WIDTH=1920

# Scraping (Afisha)
MAX_CATEGORIES=6
MIN_DELAY=1.0
MAX_DELAY=3.0
PARSE_EVENT_DETAILS=true

# Telegram (web summary)
TELEGRAM_CHANNELS_FILE=configs/telegram/channels.json

# Logging
LOG_LEVEL=INFO
JSON_LOGS=false
LOG_MAX_FILE_SIZE=10485760
```

### Scraper-Specific Configurations

-   **Afisha (Yandex)**: An optional `configs/afisha/scraper.json` file can be used. Its values will be merged with the launch parameters, with launch parameters taking precedence. See `configs/afisha/scraper.example.json` for an example.
-   **Telegram (web)**: A mandatory list of channels must be provided in `configs/telegram/channels.json`. You can create this file from the example `configs/telegram/channels.example.json`.

#### `configs/telegram/channels.json` Format

The file should be an array of objects, where each object represents a channel:

-   `name` (string, required): The channel handle without the `@` (e.g., `afisha_moscow`).
-   `title` (string, optional): A human-readable name; defaults to `name`.
-   `url` (string, optional): The full link; defaults to `https://t.me/s/<name>`.

**Example:**
```json
[
  { "name": "afisha_moscow", "title": "Afisha Moscow" },
  { "name": "theatre_news", "title": "Theatre News" }
]
```

For more details, see [CONFIG.md](CONFIG.md).

## 🏗️ Project Architecture

The project follows a modular architecture:

```text
afisha-parser/
├── src/
│   ├── main.py                    # 🚀 Entry point with async support
│   ├── config.py                  # ⚙️ Type-safe configuration (Pydantic)
│   ├── models/                    # 📋 Data models
│   ├── services/                  # 🛠️ Business logic layer
│   ├── scrapers/                  # 🕷️ Scrapers for different sources
│   ├── database/                  # 🗄️ Database layer
│   ├── utils/                     # 🔧 Utilities
│   └── exceptions/                # 🚨 Custom exceptions
├── tests/                         # 🧪 Test suite
├── logs/                          # 📝 Application logs
├── .env.example                   # 📋 Environment template
├── docker-compose.yml             # 🐳 Multi-service orchestration
├── requirements.txt               # 📦 Dependencies
├── utils/                         # 🔧 Utility scripts
│   ├── view_data.py              # 📊 Interactive data viewer
│   └── quick_stats.py            # ⚡ Quick database stats
├── ARCHITECTURE.md                # 📚 Architecture documentation
├── CONFIG.md                      # ⚙️ Configuration guide
├── DEPLOYMENT.md                  # 🚀 Deployment guide
└── README.md                      # 📖 This file
```

## 🛡️ Advanced CAPTCHA Handling

The new CAPTCHA handling system includes:

-   🔍 **Automatic Detection**: Smart algorithms to detect CAPTCHAs.
-   ⏱️ **Flexible Timeouts**: Configurable timeouts (120-300 seconds).
-   🖼️ **Screenshots**: Automatic screenshots for analysis.
-   🔄 **Session Recovery**: Continues from where it left off.
-   📊 **Statistics**: Tracks the success rate of solving CAPTCHAs.

```bash
# CAPTCHA handling settings
CAPTCHA_TIMEOUT=300          # 5 minutes to solve
CAPTCHA_CHECK_INTERVAL=2     # Check every 2 seconds
MAX_CAPTCHA_ATTEMPTS=5       # Maximum attempts
```

## 📊 Monitoring and Analytics

### Data Viewing Utilities

```bash
# Quick statistics
python utils/quick_stats.py

# Interactive data viewer
python utils/view_data.py

# Specific commands
python utils/view_data.py overview
python utils/view_data.py events 10 cinema
python utils/view_data.py search "Pushkin"
python utils/view_data.py categories

# Health check of all services
python run_parser.py health

# Direct connection to MongoDB
docker exec -it afisha_mongodb mongosh -u admin -p password123
```

### Web Dashboard (Planned)

-   📈 Real-time parsing graphs
-   🎯 Success rates by category
-   ⚡ Performance metrics
-   🚨 Error monitoring

## 🧪 Testing

```bash
# Run tests (in development)
pytest tests/

# Check types with mypy
mypy src/
```

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1.  Fork the repository.
2.  Create a feature branch (`git checkout -b feature/amazing-feature`).
3.  Commit your changes (`git commit -m 'Add amazing feature'`).
4.  Push to the branch (`git push origin feature/amazing-feature`).
5.  Open a Pull Request.

## 📄 License

This project is licensed under the MIT License. Use it freely for personal and commercial projects.