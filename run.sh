#!/usr/bin/env bash
# One-command setup + run for the Gaurya Farm Dashboard.
#   ./run.sh
#
# First run: creates a virtualenv, installs dependencies, generates a
# .env with a random secret key if one doesn't exist yet, then starts
# the server. Every run after that just starts the server.

set -e
cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv .venv
fi

source .venv/bin/activate

echo "Installing dependencies..."
pip install -q -r requirements.txt

if [ ! -f ".env" ]; then
  echo "Creating .env with default credentials (edit this file to change them)..."
  SECRET=$(python3 -c "import secrets; print(secrets.token_hex(32))")
  cat > .env <<EOF
FARM_USERNAME=admin
FARM_PASSWORD=gaurya2026
FLASK_SECRET_KEY=$SECRET
PORT=5000
FLASK_DEBUG=0
EOF
fi

set -a
source .env
set +a

echo ""
echo "Starting Gaurya Farm Dashboard on http://localhost:${PORT:-5000}"
echo "Login: $FARM_USERNAME / $FARM_PASSWORD  (change these in .env)"
echo ""

python3 app.py
