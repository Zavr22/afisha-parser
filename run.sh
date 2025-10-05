#!/bin/bash

# Запуск парсера на Mac с локальным Chrome

echo "=================================================="
echo "🚀 Yandex Afisha Parser - Mac Local Run"
echo "=================================================="
echo ""

# Проверка наличия Chrome
if [ ! -d "/Applications/Google Chrome.app" ]; then
    echo "⚠️  Google Chrome не найден!"
    echo ""
    echo "Установите Chrome:"
    echo "  brew install --cask google-chrome"
    echo "  или скачайте: https://www.google.com/chrome/"
    echo ""
    exit 1
fi

# Проверка Python
if ! command -v python3 &> /dev/null; then
    echo "⚠️  Python 3 не найден!"
    echo "Установите Python: brew install python3"
    exit 1
fi

# Создать виртуальное окружение если нет
if [ ! -d "venv" ]; then
    echo "📦 Создаю виртуальное окружение..."
    python3 -m venv venv
fi

# Активировать виртуальное окружение
echo "✓ Активирую виртуальное окружение..."
source venv/bin/activate

# Обновить pip
pip install -q --upgrade pip

# Установить зависимости
echo "📦 Устанавливаю зависимости..."
pip install -q -r requirements.txt

# Проверка MongoDB
echo ""
echo "🔍 Проверяю MongoDB..."
if ! nc -z localhost 27017 2>/dev/null; then
    echo ""
    echo "⚠️  MongoDB не запущен на localhost:27017"
    echo ""
    echo "Запускаю MongoDB в Docker..."
    docker run -d \
      --name afisha_mongodb_local \
      -p 27017:27017 \
      -e MONGO_INITDB_ROOT_USERNAME=admin \
      -e MONGO_INITDB_ROOT_PASSWORD=password123 \
      mongo:7.0 2>/dev/null
    
    if [ $? -eq 0 ]; then
        echo "✓ MongoDB запущен"
        sleep 3
    else
        # Контейнер уже существует, запустить его
        docker start afisha_mongodb_local 2>/dev/null
        echo "✓ MongoDB запущен (из существующего контейнера)"
        sleep 2
    fi
else
    echo "✓ MongoDB уже работает"
fi

# Создать директорию для логов
mkdir -p logs

# Создать .env если не существует
if [ ! -f ".env" ]; then
    echo "✓ Создаю .env файл..."
    cat > .env << EOF
MONGO_HOST=localhost
MONGO_PORT=27017
MONGO_USERNAME=admin
MONGO_PASSWORD=password123
MONGO_DB=afisha_db
HEADLESS=false
EOF
fi

# Установить переменные окружения
export MONGO_HOST=localhost
export HEADLESS=false

echo ""
echo "=================================================="
echo "🎯 Какую версию запустить?"
echo "=================================================="
echo ""
echo "1) Selenium (рекомендуется) - лучше обходит CAPTCHA"
echo "2) Playwright - быстрее, но чаще CAPTCHA"
echo ""
read -p "Выберите [1/2]: " choice

echo ""
echo "=================================================="
echo "🚀 Запускаю парсер..."
echo "=================================================="
echo ""
echo "✓ Chrome браузер откроется автоматически"
echo "✓ Вы увидите всё что происходит"
echo "✓ Можете вручную решить CAPTCHA если появится"
echo "✓ Нажмите Ctrl+C для остановки"
echo ""
echo "=================================================="
echo ""

echo "📌 Используется: Selenium + undetected-chromedriver"
python src/main.py

echo ""
echo "=================================================="
echo "✓ Парсер завершил работу"
echo "=================================================="
echo ""
echo "Посмотреть данные:"
echo "  python view_data.py"
echo ""
echo "Или через MongoDB:"
echo "  docker exec -it afisha_mongodb_local mongosh -u admin -p password123"
echo ""

