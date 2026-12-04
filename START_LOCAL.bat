@echo off
cd /d "%~dp0"
title FoodInsightAI - Local Mode

if not exist .venv\Scripts\python.exe (
    echo Please run SETUP_LOCAL.bat first.
    pause
    exit /b 1
)

if not exist frontend\node_modules (
    echo Please run SETUP_LOCAL.bat first.
    pause
    exit /b 1
)

if not exist .env (
    echo Configure your .env file first.
    pause
    exit /b 1
)

if not exist database\foodinsight.db (
    echo Database preparation is required.
    pause
    exit /b 1
)

if not exist vector_store\food_recipe.index (
    echo Vector store preparation is required.
    pause
    exit /b 1
)

if not exist models\all-MiniLM-L6-v2\config.json (
    echo Embedding model preparation is required.
    pause
    exit /b 1
)

start "FoodInsightAI Backend" cmd /k ".venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000"

start "FoodInsightAI Frontend" /D "%~dp0frontend" cmd /k "npm run dev -- --host 127.0.0.1 --port 5173 --strictPort"

timeout /t 10 /nobreak >nul
start http://localhost:5173