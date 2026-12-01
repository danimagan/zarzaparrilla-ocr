@echo off
rem Doble clic para abrir Zarzaparrilla OCR en Windows con WSL (Ubuntu). Cierra esta ventana para apagarla.
rem Sin WSL, usa "Abrir en Windows.bat".
title Zarzaparrilla OCR
wsl --cd "%~dp0." -e .venv-wsl/bin/python app.py
if errorlevel 1 pause
