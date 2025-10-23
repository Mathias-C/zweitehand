#!/bin/bash
# run_local.sh - Run automation on host machine while backend runs in Docker
#
# This script is the recommended way to run Zweitehand in "host automation mode"
# where the browser automation uses your local Chrome/ChromeDriver but the
# backend API runs in Docker.
#
# Usage: ./run_local.sh

set -e

echo "🚀 Starting Zweitehand in host automation mode..."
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

if ! command -v "$CHROMEDRIVER_PATH" &> /dev/null; then
    echo "⚠️  Warning: ChromeDriver not found at: $CHROMEDRIVER_PATH"
    echo "Please install ChromeDriver or update CHROMEDRIVER_PATH in .env"
    echo ""
    echo "macOS installation:"
    echo "  brew install --cask chromedriver"
    echo ""
fi

# Check for Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Error: Docker not found!"
    echo "Please install Docker: https://www.docker.com/products/docker-desktop"
    exit 1
fi

echo "✅ Environment check passed"
echo ""

# Build and start Docker containers (backend + frontend)
echo "🐳 Building and starting Docker containers..."
docker-compose up --build -d backend frontend

echo ""
echo "✅ Services started!"
echo ""
echo "📊 Backend API: http://localhost:${BACKEND_PORT:-8000}"
echo "🎨 Frontend UI: http://localhost:${FRONTEND_PORT:-3000}"
echo ""
echo "🔍 Automation mode: HOST (uses your local browser)"
echo "📝 Dry run: ${DRY_RUN:-false}"
echo ""
echo "To view logs:"
echo "  docker-compose logs -f backend"
echo "  docker-compose logs -f frontend"
echo ""
echo "To stop:"
echo "  docker-compose down"
echo ""
echo "🎉 Ready! Open http://localhost:${FRONTEND_PORT:-3000} in your browser"
