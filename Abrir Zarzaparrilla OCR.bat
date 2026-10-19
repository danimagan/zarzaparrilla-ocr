@echo off
rem Doble clic para abrir Zarzaparrilla OCR (se ejecuta dentro de WSL). Cierra esta ventana para apagarla.
title Zarzaparrilla OCR
wsl --cd "%~dp0." -e .venv-wsl/bin/python app.py
if errorlevel 1 pause
