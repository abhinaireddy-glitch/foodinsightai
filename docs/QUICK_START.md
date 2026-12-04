
# FoodInsightAI - Quick Start Guide

## Prerequisites

Install Python 3.11 and Node.js 24 LTS.

Python:
https://www.python.org/downloads/

Node.js:
https://nodejs.org/

Docker Desktop is optional.

## First-Time Setup

1. Extract the ZIP into a local folder.
2. Double-click SETUP_LOCAL.bat.
3. Wait until dependency installation completes.
4. Download datasets as explained in
   docs/DATA_REBUILD.md.
5. Place the CSV files in the required folders.
6. Double-click PREPARE_DATA.bat.
7. Wait until database and vector store
   preparation completes.

## Configure AI and Authentication

Open the .env file using Notepad or VS Code.

Obtain your own Gemini API key:
https://aistudio.google.com/apikey

Set GEMINI_API_KEY to your key.

Set GEMINI_MODEL=gemini-flash-lite-latest

Generate a JWT secret in PowerShell:

    .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"

Set JWT_SECRET_KEY to the generated value.

Never share your .env file.

## Option A - Without Docker

Double-click START_LOCAL.bat.

Keep both terminal windows open.

## Option B - With Docker

Open Docker Desktop.

Double-click START_DOCKER.bat.

## Open the Application

Frontend: http://localhost:5173
Backend: http://localhost:8000
API documentation: http://localhost:8000/docs

Create a new demonstration account.

## Suggested Demonstration

1. Register and log in.
2. Open dietary preferences.
3. Select Vegetarian.
4. Exclude Peanut.
5. Set minimum protein to 20 g.
6. Save preferences.
7. Ask the AI:
   Suggest a high protein vegetarian recipe.
8. Explain the retrieved sources.
9. Demonstrate Recipe Explorer.
10. Search for apple in Nutrition Lookup.
11. Open Knowledge Base.
12. Log out and log in to show persistence.

## Important

Do not start Docker and local mode simultaneously.

Both use ports 8000 and 5173.

Docker and non-Docker execution have been tested
on the original prepared application.

A complete fresh installation has not yet been
independently verified.

If data preparation fails, preserve the error
message and contact the team lead.
