# FoodInsightAI

AI-Powered Personalized Food and Recipe Assistant

Team: G1515

## Project Overview

FoodInsightAI combines food knowledge retrieval,
nutrition analysis, recipe recommendations and
personalized AI-generated responses.

## Implemented Features

- User registration and login
- Argon2 password hashing and JWT authentication
- Persistent dietary and allergy preferences
- Natural language food queries
- Recipe search and nutrition filters
- USDA nutrition lookup
- Ingredient substitution suggestions
- Semantic search using FAISS
- Retrieval-Augmented Generation (RAG)
- Source references and allergy warnings
- Responsive React interface
- Custom FoodInsightAI favicon
- Docker deployment

## Technology Stack

Frontend: React, Vite, Lucide React
Backend: Python, FastAPI
Database: SQLite
Embedding model: all-MiniLM-L6-v2
Vector search: FAISS
LLM: Google Gemini
Authentication: JWT and Argon2
Deployment: Docker Compose

## Running the Prepared Application

Ensure the database, embedding model and vector
store have been prepared.

Create a .env file using .env.example.
Configure your own Gemini API key and JWT secret.

Run:

    docker compose up -d --build

Frontend: http://localhost:5173
Backend: http://localhost:8000
API documentation: http://localhost:8000/docs

See docs/TEAM_SETUP.md for initial setup.

## Disclaimer

This is an academic prototype, not a medical
or professional nutrition advisory system.
