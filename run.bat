@echo off
rem Windows launcher: installs the libraries (first run only) and starts MPLAYER.
cd /d "%~dp0"

python -c "import pygame, mutagen" >nul 2>&1
if errorlevel 1 (
    echo Installing required libraries, please wait...
    python -m pip install -r requirements.txt
    if errorlevel 1 (
        echo.
        echo Could not install the libraries. Is Python installed and added to PATH?
        pause
        exit /b 1
    )
)

python run.py
if errorlevel 1 pause
