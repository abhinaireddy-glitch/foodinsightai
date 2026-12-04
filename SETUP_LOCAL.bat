@echo off
cd /d "%~dp0"
title FoodInsightAI - Automatic Setup

echo Checking Python 3.11...
py -3.11 --version
if errorlevel 1 goto failed

echo Checking Node.js...
node --version
if errorlevel 1 goto failed

echo Checking npm...
call npm --version
if errorlevel 1 goto failed

if not exist .venv\Scripts\python.exe (
    py -3.11 -m venv .venv
    if errorlevel 1 goto failed
)

echo Installing Python dependencies...

.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto failed

.venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cpu
if errorlevel 1 goto failed

.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if errorlevel 1 goto failed

echo Installing frontend dependencies...

pushd frontend
call npm ci
if errorlevel 1 (
    popd
    goto failed
)
popd

if not exist .env (
    copy .env.example .env
    echo Configure your Gemini API key and JWT secret.
)

echo.
echo Dependency installation completed.
echo Prepare the database, model and vector store.
echo See docs\DATA_REBUILD.md.
echo Then run START_LOCAL.bat.
pause
exit /b 0

:failed
echo.
echo Setup failed. Check the error above.
pause
exit /b 1