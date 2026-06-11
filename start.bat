@echo off
REM Simple launcher without any special characters
REM Double-click this file to start

cd /d "C:\Users\ARKESTR\my-projects\vibe-sound-pro"

:: Try python first, then py
python gui.py 2>nul
if errorlevel 1 (
    py gui.py 2>nul
    if errorlevel 1 (
        echo ERROR: Python not found
        echo Install Python from https://python.org
        pause
    )
)
