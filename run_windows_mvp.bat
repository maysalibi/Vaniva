@echo off
setlocal
cd /d %~dp0
if not exist .venv (
  echo Creating virtual environment...
  python -m venv .venv
)
call .venv\Scripts\activate
if not exist .venv\.deps_installed (
  echo Installing dependencies...
  pip install -r backend\requirements.txt
  if %errorlevel%==0 echo ok> .venv\.deps_installed
)
echo Starting Vaniva...
python windows_agent\app.py
