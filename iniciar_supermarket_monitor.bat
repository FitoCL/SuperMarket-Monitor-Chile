@echo off
title SuperMarket-Monitor - Radar de Precios & Canasta Inteligente
cd /d "%~dp0"

echo Iniciando SuperMarket-Monitor en http://127.0.0.1:8085 ...
start "" cmd /c "timeout /t 2 /nobreak >nul && start http://127.0.0.1:8085"
python app.py

pause
