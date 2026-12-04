@echo off
cd /d "%~dp0"
title FoodInsightAI - Data Preparation

if not exist .venv\Scripts\python.exe (
    echo Please run SETUP_LOCAL.bat first.
    pause
    exit /b 1
)

echo Starting automated data preparation...
echo This may take several minutes.

.venv\Scripts\python.exe backend\rebuild_data.py

if errorlevel 1 (
    echo.
    echo Data preparation stopped or failed.
    echo Check the message above.
    pause
    exit /b 1
)

echo.
echo Data preparation completed successfully.
pause