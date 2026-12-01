@echo off
setlocal
rem Doble clic para abrir Zarzaparrilla OCR en Windows, sin WSL. Cierra esta ventana para apagarla.
rem La primera vez, y cuando cambia requirements.txt, prepara el entorno .venv con Flask y PyMuPDF (necesita internet).
chcp 65001 >nul
title Zarzaparrilla OCR
cd /d "%~dp0"

set "VENV_PY=.venv\Scripts\python.exe"
rem Copia de requirements.txt tal y como se instaló: si cambia (al actualizar la app), se reinstala
set "INSTALADO=.venv\requisitos-instalados.txt"
if exist "%INSTALADO%" fc /b requirements.txt "%INSTALADO%" >nul 2>nul && goto abrir

echo.
if not exist ".venv" echo   Preparando Zarzaparrilla OCR. Solo pasa la primera vez y necesita internet...
rem Al actualizar se crea el entorno de cero, para que no queden paquetes de versiones anteriores
if exist ".venv" echo   Actualizando Zarzaparrilla OCR. Necesita internet...
if exist ".venv" rmdir /s /q ".venv"
echo.
call :crear_entorno
if not exist "%VENV_PY%" goto sin_python
"%VENV_PY%" -m pip install --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 goto sin_paquetes
copy /y requirements.txt "%INSTALADO%" >nul
if exist ".venv\instalado.txt" del ".venv\instalado.txt"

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
