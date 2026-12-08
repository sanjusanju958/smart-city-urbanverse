#!/usr/bin/env bash
set -e

echo "========================================================"
echo "  UrbanVerse - Generative AI Smart City Platform"
echo "========================================================"
echo ""

# 1. Check Python
if ! command -v python3 &>/dev/null; then
    echo "[ERROR] python3 could not be found. Please install Python 3.10+."
    exit 1
fi

# 2. Virtual Environment
if [ ! -d "venv" ]; then
    echo "[1/3] Creating virtual environment (venv)..."
    python3 -m venv venv
    echo "[2/3] Installing dependencies..."
    source venv/bin/activate
    pip install --upgrade pip
    pip install -r requirements.txt
else
    source venv/bin/activate
fi

# 3. Create .env from template if missing
if [ ! -f ".env" ] && [ -f ".env.example" ]; then
    echo "[INFO] Creating .env from .env.example..."
    cp .env.example .env
fi

# 4. Launch server
echo ""
echo "[3/3] Starting UrbanVerse Development Server..."
echo ""
echo "========================================================"
echo "  Open in your browser: http://127.0.0.1:8000/"
echo "  Demo Login: admin@urbanverse.local / AdminPass2026!"
echo "  Public Viewer: Open without login at /workspace/viewer/"
echo "========================================================"
echo ""

python manage.py runserver

