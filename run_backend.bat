@echo off
setlocal
cd /d %~dp0
if not exist .venv (
  echo Creating virtual environment...
  python -m venv .venv
)
call .venv\Scripts\activate
if not exist .venv\.deps_installed (
  echo Installing backend dependencies...
  pip install -r backend\requirements.txt
  if %errorlevel%==0 echo ok> .venv\.deps_installed
)
if not exist .env (
  copy .env.example .env >nul
  echo Created .env from .env.example
)
echo Starting Vaniva backend on http://127.0.0.1:8000
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
