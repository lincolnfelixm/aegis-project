#!/usr/bin/env bash
# SOC AI Toolkit — Initial Setup Script
set -euo pipefail

echo "=== SOC AI Toolkit Setup ==="

# Check prerequisites
command -v docker >/dev/null 2>&1 || { echo "ERROR: docker is required but not installed."; exit 1; }
command -v docker compose >/dev/null 2>&1 || { echo "ERROR: docker compose is required but not installed."; exit 1; }

# Create .env if not exists
if [ ! -f .env ]; then
    echo "Creating .env from .env.example..."
    cp .env.example .env
    echo "  -> Edit .env with your API keys (optional)"
else
    echo ".env already exists, skipping."
fi

# Build and start
echo ""
echo "Building containers..."
docker compose build

echo ""
echo "Starting services..."
docker compose up -d

echo ""
echo "Waiting for services to be healthy..."
sleep 5

# Check health
echo ""
echo "Checking backend health..."
curl -s http://localhost:8000/health | python3 -m json.tool 2>/dev/null || echo "Backend not ready yet — try again in a few seconds."

echo ""
echo "=== Setup Complete ==="
echo "  Frontend: http://localhost:5173"
echo "  API Docs: http://localhost:8000/docs"
echo "  Health:   http://localhost:8000/health"
