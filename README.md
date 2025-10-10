# 🎭 Yandex Afisha Parser

A Python-based web scraper that extracts event information from Yandex.Afisha (for Moscow) and saves it to a MongoDB database.

This project is designed to be resilient and user-friendly, using `undetected-chromedriver` to handle bot detection and providing a straightforward setup with Docker.

## ✨ Features

- **Multi-Category Scraping**: Gathers events from various categories like Cinema, Concerts, Theatre, and more.
- **Dynamic Content Handling**: Automatically clicks "Show More" buttons to load and parse all events on a page.
- **Bot Detection Evasion**: Uses `undetected-chromedriver` to appear as a regular user, reducing the chance of being blocked.
- **Manual CAPTCHA Solving**: If a CAPTCHA is detected, the script pauses and waits for you to solve it in the browser, then seamlessly resumes.
- **Persistent Storage**: Saves scraped data to a MongoDB database, automatically preventing duplicate entries.
- **Easy Setup**: Get started quickly with a single command using Docker Compose or a convenient shell script.

## 🚀 Quick Start

### Docker (Recommended)

This is the easiest way to run the parser and the database together.

```bash
# Build and run the entire system (parser + MongoDB)
docker-compose up --build
```

### Local Setup (macOS / Linux)

A convenience script is provided to automate the setup process.

```bash
# 1. Clone the repository
git clone <repository-url>
cd <repository-directory>

# 2. Run the setup script
# This will create a virtual environment, install dependencies,
# start MongoDB in Docker, and launch the parser.
bash run.sh
```

## 📋 Requirements

- **Python 3.9+**
- **Docker** and **Docker Compose**
- **Google Chrome** (required for local execution)

## 🔧 Usage

### Running the Parser

Once the setup is complete, you can run the parser using one of the methods described in the **Quick Start** section. The parser will log its progress to the console and to a file in the `logs/` directory.

### Viewing Scraped Data

A utility script is provided to get a quick overview of the data in the database.

```bash
# Display statistics and view the 5 most recently added events
python view_data.py
```

For a more detailed view, you can connect directly to the MongoDB instance:

```bash
# Connect to the MongoDB container
docker exec -it afisha_mongodb mongosh -u admin -p password123

# Inside the mongosh shell:
> use afisha_db
> db.events.find().pretty()
```

## 🗂️ Project Structure

```
afisha-parser/
├── src/
│   ├── main.py           # Main entry point for the application
│   ├── scraper.py        # Core scraping logic (Selenium + undetected-chromedriver)
│   ├── database.py       # MongoDB connection and data handling
│   └── config.py         # All configuration settings
├── logs/                 # Stores log files
├── run.sh                # Setup and execution script for Mac/Linux
├── docker-compose.yml    # Docker Compose configuration for the system
├── Dockerfile            # Dockerfile for the Python parser application
├── requirements.txt      # Python dependencies
├── view_data.py          # Utility to view data from the database
└── README.md             # This file
```

## ⚙️ Configuration

Key settings can be adjusted in `src/config.py` or by setting environment variables:

- `MONGO_HOST`: MongoDB host (default: `localhost`).
- `MONGO_PORT`: MongoDB port (default: `27017`).
- `MONGO_DB`: The name of the database (default: `afisha_db`).
- `HEADLESS`: Run the browser in headless mode (`true` or `false`).
- `MAX_CATEGORIES`: Limit the number of categories to scrape (e.g., `5`).
- `PARSE_EVENT_DETAILS`: Whether to scrape detailed info from each event page (slower).
- `CAPTCHA_WAIT_TIMEOUT`: How long to wait for manual CAPTCHA solving (in seconds).

## 🤖 Anti-CAPTCHA Workflow

The parser is designed to handle CAPTCHAs gracefully:

1.  When a CAPTCHA is detected, the browser window will remain open.
2.  The parser will pause and log a warning message, waiting for up to **120-180 seconds**.
3.  Solve the CAPTCHA manually in the browser.
4.  Once solved, the parser will automatically detect the change and continue its work.

## 📝 Logging

Logs are saved to the following locations:
- **Local**: `logs/parser.log`
- **Docker**: `/app/logs/parser.log`

Debug screenshots for CAPTCHA events or errors are also saved in the same directory.

## 📄 License

This project is licensed under the MIT License.