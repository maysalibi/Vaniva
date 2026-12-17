@echo off
setlocal
cd /d %~dp0
if not exist .env copy .env.example .env >nul
start "Vaniva Backend" cmd /k "cd /d %~dp0 && run_backend.bat"
timeout /t 4 /nobreak >nul
start "Vaniva" cmd /k "cd /d %~dp0 && run_windows_mvp.bat"
echo Vaniva is starting...
echo Backend: http://127.0.0.1:8000/docs
echo Pour activer l'IA: ouvre Settings dans Vaniva et colle ta cle API, puis redemarre le backend.
