#!/bin/bash
# Quick setup script for Linux

set -e

echo "========================================"
echo "Job AI Agent - Quick Setup"
echo "========================================"

# Check Python
echo -e "\n[1/5] Checking Python installation..."
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 not found. Please install Python 3.10+"
    exit 1
fi
PYTHON_VERSION=$(python3 --version)
echo "✓ $PYTHON_VERSION"

# Create virtual environment
echo -e "\n[2/5] Creating virtual environment..."
if [ -d ".venv" ]; then
    echo "Virtual environment already exists"
else
    python3 -m venv .venv
    echo "✓ Virtual environment created"
fi

# Activate and install dependencies
echo -e "\n[3/5] Installing dependencies..."
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# Install Playwright browsers
echo -e "\n[4/5] Installing Playwright browsers..."
playwright install chromium

# Create .env if not exists
echo -e "\n[5/5] Setting up configuration..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "✓ .env file created (please edit with your credentials)"
else
    echo ".env file already exists"
fi

# Test configuration
echo -e "\nTesting configuration..."
if ! grep -q "SERPAPI_KEY=.\+" .env; then
    echo "⚠ SERPAPI_KEY not configured"
fi
if ! grep -q "GOOGLE_SHEET_ID=.\+" .env; then
    echo "⚠ GOOGLE_SHEET_ID not configured"
fi

# Summary
echo -e "\n========================================"
echo "Setup Complete!"
echo "========================================"
echo -e "\nNext steps:"
echo "1. Edit .env with your credentials:"
echo "   nano .env"
echo "2. Place service_account.json in config/"
echo "3. Run test:"
echo "   source .venv/bin/activate && python src/main.py --test"
echo "4. Run continuous:"
echo "   python src/main.py --continuous"
echo "5. Install as service:"
echo "   See deployment/LINUX_DEPLOYMENT.md"
echo -e "\nDashboard will be at: http://localhost:8080/dashboard"
