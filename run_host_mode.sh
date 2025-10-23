#!/bin/bash
# run_host_mode.sh - Run backend locally + frontend in Docker
#
# This is the TRUE host mode where backend runs on your Mac
# and can directly access your local Chrome browser
#
# Usage: ./run_host_mode.sh

set -e

echo "🚀 Starting Zweitehand in TRUE host automation mode..."
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "❌ Error: .env file not found!"
    echo "Please copy .env.example to .env and fill in your credentials:"
    echo "  cp .env.example .env"
    echo "  nano .env"
    exit 1
fi

# Load environment variables
set -a
source .env
set +a

# Check for ChromeDriver
if [ -z "$CHROMEDRIVER_PATH" ]; then
    CHROMEDRIVER_PATH="chromedriver"
fi

if ! command -v "$CHROMEDRIVER_PATH" &> /dev/null && [ ! -f "$CHROMEDRIVER_PATH" ]; then
    echo "⚠️  Warning: ChromeDriver not found at: $CHROMEDRIVER_PATH"
    echo "Please install ChromeDriver or update CHROMEDRIVER_PATH in .env"
    echo ""
    echo "macOS installation:"
    echo "  brew install --cask chromedriver"
    echo ""
fi

# Check for Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Error: Python3 not found!"
    echo "Please install Python 3.11+: brew install python@3.11"
    exit 1
fi

echo "✅ Environment check passed"
echo ""

# Install backend dependencies if needed
if [ ! -d "backend/venv" ]; then
    echo "📦 Creating Python virtual environment..."
    cd backend
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    cd ..
    echo "✅ Dependencies installed"
else
    echo "📦 Virtual environment already exists"
fi

# Start frontend in Docker
echo "🐳 Starting frontend in Docker..."
docker-compose up -d frontend

echo ""
echo "🐍 Starting backend locally..."
cd backend
source venv/bin/activate

# Export environment variables for backend
export EBAY_USERNAME="${EBAY_USERNAME}"
export EBAY_PASSWORD="${EBAY_PASSWORD}"
export VINTED_EMAIL="${VINTED_EMAIL}"
export VINTED_PASSWORD="${VINTED_PASSWORD}"
export AUTOMATION_MODE="host"
export CHROMEDRIVER_PATH="${CHROMEDRIVER_PATH}"
export DRY_RUN="${DRY_RUN:-false}"
export BACKEND_PORT="${BACKEND_PORT:-8000}"
export CORS_ORIGINS="${CORS_ORIGINS:-http://localhost:5173,http://localhost:3000}"

echo ""
echo "✅ Backend starting..."
echo ""
echo "📊 Backend API: http://localhost:${BACKEND_PORT:-8000}"
echo "🎨 Frontend UI: http://localhost:${FRONTEND_PORT:-3000}"
echo ""
echo "🔍 Automation mode: HOST (uses your local browser)"
echo "📝 Dry run: ${DRY_RUN:-false}"
echo ""
echo "Chrome will open on your screen when automation runs!"
echo ""
echo "To stop:"
echo "  Press Ctrl+C to stop backend"
echo "  docker-compose stop frontend"
echo ""
echo "🎉 Ready! Open http://localhost:${FRONTEND_PORT:-3000} in your browser"
echo ""

# Run backend
uvicorn app.main:app --host 0.0.0.0 --port ${BACKEND_PORT:-8000}
