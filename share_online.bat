@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PORT=%1
if "%PORT%"=="" set PORT=8000

powershell -NoProfile -Command "try { $r = Invoke-WebRequest -UseBasicParsing -TimeoutSec 1 http://127.0.0.1:%PORT%/health; exit 0 } catch { exit 1 }"
if %ERRORLEVEL% NEQ 0 (
    echo Uruchamiam serwer gry w tle na porcie %PORT%...
    where py >nul 2>nul
    if %ERRORLEVEL%==0 (
        start "Organ ATTACK Server" /min py server.py %PORT%
    ) else (
        start "Organ ATTACK Server" /min python server.py %PORT%
    )
    timeout /t 2 /nobreak >nul
)

echo ============================================================
echo  Tworzenie publicznego linku WWW dla portu %PORT%...
echo  Wyslij znajomym link https://... ktory pojawi sie ponizej.
echo  Zatrzymaj kombinacja Ctrl+C.
echo ============================================================

where cloudflared >nul 2>nul
if %ERRORLEVEL%==0 (
    cloudflared tunnel --url http://localhost:%PORT%
    goto :eof
)
where ngrok >nul 2>nul
if %ERRORLEVEL%==0 (
    ngrok http %PORT%
    goto :eof
)
ssh -o StrictHostKeyChecking=no -o ServerAliveInterval=30 -R 80:localhost:%PORT% nokey@localhost.run
pause
