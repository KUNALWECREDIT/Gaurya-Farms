@echo off
REM One-command setup + run for the Gaurya Farm Dashboard.
REM   run.bat

cd /d "%~dp0"

if not exist ".venv" (
  echo Creating virtual environment...
  python -m venv .venv
)

call .venv\Scripts\activate.bat

echo Installing dependencies...
pip install -q -r requirements.txt

if not exist ".env" (
  echo Creating .env with default credentials (edit this file to change them)...
  python -c "import secrets; print('FARM_USERNAME=admin'); print('FARM_PASSWORD=gaurya2026'); print('FLASK_SECRET_KEY=' + secrets.token_hex(32)); print('PORT=5000'); print('FLASK_DEBUG=0')" > .env
)

for /f "tokens=1,2 delims==" %%a in (.env) do set %%a=%%b

echo.
echo Starting Gaurya Farm Dashboard on http://localhost:%PORT%
echo Login: %FARM_USERNAME% / %FARM_PASSWORD%  (change these in .env)
echo.

python app.py
