@echo off
cd /d "%~dp0"

where py >nul 2>nul
if not errorlevel 1 (
  start "SerpDesk local" cmd /k py -3 "%~dp0serpdesk_local.py"
) else (
  where python >nul 2>nul
  if errorlevel 1 (
    echo Instale o Python 3 para abrir o SerpDesk.
    pause
    exit /b 1
  )
  start "SerpDesk local" cmd /k python "%~dp0serpdesk_local.py"
)

timeout /t 3 /nobreak >nul
start "" "http://127.0.0.1:8765/SerpDesk.html"
