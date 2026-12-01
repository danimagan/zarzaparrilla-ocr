@echo off
setlocal
rem Doble clic para abrir Zarzaparrilla OCR en Windows, sin WSL. Cierra esta ventana para apagarla.
rem La primera vez crea un entorno de Python en .venv e instala Flask y PyMuPDF (necesita internet).
chcp 65001 >nul
title Zarzaparrilla OCR
cd /d "%~dp0"

set "VENV_PY=.venv\Scripts\python.exe"
if exist ".venv\instalado.txt" goto abrir

echo.
echo   Preparando Zarzaparrilla OCR. Solo pasa la primera vez y necesita internet...
echo.
if not exist "%VENV_PY%" call :crear_entorno
if not exist "%VENV_PY%" goto sin_python
"%VENV_PY%" -m pip install --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 goto sin_paquetes
echo ok> ".venv\instalado.txt"

:abrir
"%VENV_PY%" app.py %*
if errorlevel 1 pause
exit /b

:crear_entorno
where py >nul 2>nul
if not errorlevel 1 (
  py -3 -m venv .venv
  exit /b
)
python -m venv .venv >nul 2>nul
exit /b

:sin_python
echo   No encuentro Python. Instálalo desde https://www.python.org/downloads/
echo   marcando "Add python.exe to PATH", y vuelve a abrir este archivo.
echo.
pause
exit /b 1

:sin_paquetes
echo.
echo   No se han podido instalar Flask y PyMuPDF. Revisa la conexión a internet
echo   y vuelve a abrir este archivo.
echo.
pause
exit /b 1
