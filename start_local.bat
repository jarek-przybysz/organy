@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PORT=%1
if "%PORT%"=="" set PORT=8000
echo Uruchamiam serwer gry Bardzo Ostry Dyzur (Organ ATTACK!) na porcie %PORT%...
where py >nul 2>nul
if %ERRORLEVEL%==0 (
    py server.py %PORT%
) else (
    python server.py %PORT%
)
pause
