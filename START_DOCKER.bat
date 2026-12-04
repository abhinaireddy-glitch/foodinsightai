@echo off
cd /d "%~dp0"
title FoodInsightAI - Docker

docker info >nul 2>&1
if errorlevel 1 (
    echo Please start Docker Desktop first.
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

docker compose up -d --build
if errorlevel 1 (
    echo Docker startup failed.
    pause
    exit /b 1
)

start http://localhost:5173
echo FoodInsightAI containers started.
pause