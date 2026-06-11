@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
title Vibe Sound Production - AI Sound Assistant
color 0A

echo ==========================================
echo   Vibe Sound Production
echo   AI Assistant for Sound Engineers
echo ==========================================
echo.

cd /d "C:\Users\ARKESTR\my-projects\vibe-sound-pro"

REM Check Python
echo [INFO] Checking Python...
set "PYTHON_CMD="

python --version >nul 2>&1
if !errorlevel! equ 0 (
    set "PYTHON_CMD=python"
    echo [OK] Found python
) else (
    py --version >nul 2>&1
    if !errorlevel! equ 0 (
        set "PYTHON_CMD=py"
        echo [OK] Found py
    ) else (
        echo [ERROR] Python not found! Install Python 3.8+
        echo Download: https://python.org
        pause
        exit /b 1
    )
)

REM Check dependencies
echo [INFO] Checking dependencies...
!PYTHON_CMD! -c "import yaml,requests" >nul 2>&1
if !errorlevel! neq 0 (
    echo [INFO] Installing dependencies...
    !PYTHON_CMD! -m pip install -r requirements.txt
    if !errorlevel! neq 0 (
        echo [ERROR] Failed to install dependencies
        pause
        exit /b 1
    )
)

REM Launch GUI
echo.
echo [LAUNCH] Starting application...
echo.

!PYTHON_CMD! gui.py

if !errorlevel! neq 0 (
    echo.
    echo [ERROR] Launch failed!
    echo Check config/settings.yaml
    pause
)

endlocal
