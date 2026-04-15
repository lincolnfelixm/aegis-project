#!/usr/bin/env bash
# SOC AI Toolkit — Initial Setup Script
set -euo pipefail

echo "=== SOC AI Toolkit Setup ==="

# ---- .env ----
if [ ! -f .env ]; then
    echo "Creating .env from .env.example..."
    cp .env.example .env
    echo "  -> Edit .env with your API keys (optional)"
else
    echo ".env already exists, skipping."
fi

# ---- Python dependencies ----
echo ""
echo "Installing Python dependencies..."
pip install -r backend/requirements.txt

# ---- Node dependencies ----
echo ""
echo "Installing frontend dependencies..."
cd frontend && npm install && cd ..

# ---- Ollama ----
echo ""
echo "Setting up Ollama (local AI)..."

# Read the model name from .env or default
OLLAMA_MODEL="${OLLAMA_MODEL:-llama3.1:8b}"

if command -v ollama >/dev/null 2>&1; then
    echo "Ollama is installed: $(ollama --version)"
else
    echo "Ollama is not installed."
    echo "  Install from: https://ollama.com/download"
    echo "  Windows:  winget install Ollama.Ollama"
    echo "  macOS:    brew install ollama"
    echo "  Linux:    curl -fsSL https://ollama.com/install.sh | sh"
    echo ""
    echo "After installing, re-run this script to pull the model."
    echo ""
fi

if command -v ollama >/dev/null 2>&1; then
    echo "Pulling model: ${OLLAMA_MODEL} ..."
    ollama pull "${OLLAMA_MODEL}"
    echo "Model ${OLLAMA_MODEL} is ready."
fi

# ---- Done ----
echo ""
echo "=== Setup Complete ==="
echo ""
echo "Start the backend:"
echo "  cd backend && uvicorn main:app --reload --host 0.0.0.0 --port 8000"
echo ""
echo "Start the frontend:"
echo "  cd frontend && npm run dev"
echo ""
echo "  Frontend: http://localhost:5097"
echo "  API Docs: http://localhost:8000/docs"
echo "  Health:   http://localhost:8000/health"
