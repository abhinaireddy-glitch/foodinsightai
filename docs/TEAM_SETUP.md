# Team Setup Guide

## Prerequisites

- Python 3.11
- Node.js and npm
- Docker Desktop
- Internet access
- Gemini API key

## Step 1: Python Environment

Open PowerShell in the project folder.

    py -3.11 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
    python -m pip install -r backend/requirements.txt

## Step 2: Environment Configuration

    Copy-Item .env.example .env

Generate a JWT secret:

    python -c "import secrets; print(secrets.token_hex(32))"

Set GEMINI_API_KEY and JWT_SECRET_KEY in .env.

Never share this file.

## Step 3: Dataset Preparation

Obtain the datasets listed in DATA_SOURCES.md.

Prepare the SQLite database, embedding model
and FAISS vector store using the project data
preparation scripts.

See DATA_REBUILD.md for the rebuild sequence.

## Step 4: Authentication Migration

After preparing the database, run:

    python -m backend.migrate_auth

## Step 5: Start Docker

Open Docker Desktop and wait for it to start.

    docker compose up -d --build
    docker compose ps

## Step 6: Open Application

Frontend:
http://localhost:5173

Backend:
http://localhost:8000

API documentation:
http://localhost:8000/docs

Create your own fictional demonstration account.

## Stop Application

    docker compose down

## Troubleshooting

Check container status:

    docker compose ps

Check backend logs:

    docker compose logs backend --tail 50

Check frontend logs:

    docker compose logs frontend --tail 50

Rebuild frontend only:

    docker compose up -d --build --no-deps frontend

## Security

Do not share API keys, JWT secrets, password
hashes, personal account records or private
database backups.
