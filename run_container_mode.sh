#!/bin/bash
# run_container_mode.sh - Run everything in containers including Selenium
#
# This mode runs Selenium in a Docker container with VNC for viewing.
# Use this if you can't or don't want to use local ChromeDriver.
#
# Usage: ./run_container_mode.sh

set -e

echo "🚀 Starting Zweitehand in container automation mode..."
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "❌ Error: .env file not found!"
    echo "Please copy .env.example to .env and fill in your credentials:"
    echo "  cp .env.example .env"
    echo "  nano .env"
    exit 1
fi

# Update .env to use container mode
echo "📝 Setting AUTOMATION_MODE=container in .env..."
if grep -q "^AUTOMATION_MODE=" .env; then
    sed -i.bak 's/^AUTOMATION_MODE=.*/AUTOMATION_MODE=container/' .env
else
    echo "AUTOMATION_MODE=container" >> .env
fi

# Check for Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Error: Docker not found!"
    echo "Please install Docker: https://www.docker.com/products/docker-desktop"
    exit 1
fi

echo "✅ Environment check passed"
echo ""

# Build and start all containers including Selenium
echo "🐳 Building and starting all Docker containers..."
docker-compose up --build -d

echo ""
echo "✅ All services started!"
echo ""
echo "📊 Backend API: http://localhost:${BACKEND_PORT:-8000}"
echo "🎨 Frontend UI: http://localhost:${FRONTEND_PORT:-3000}"
echo "🖥️  Selenium VNC: http://localhost:7900 (password: secret)"
echo ""
echo "🔍 Automation mode: CONTAINER (Selenium in Docker)"
echo "📝 Dry run: ${DRY_RUN:-false}"
echo ""
echo "⚠️  Important: To see the browser automation, open http://localhost:7900"
echo ""
echo "To view logs:"
echo "  docker-compose logs -f backend"
echo "  docker-compose logs -f selenium"
echo ""
echo "To stop:"
echo "  docker-compose down"
echo ""
echo "🎉 Ready! Open http://localhost:${FRONTEND_PORT:-3000} in your browser"
