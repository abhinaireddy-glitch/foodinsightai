# System Architecture

## Presentation Layer

React provides authentication, AI chat,
recipe exploration, nutrition lookup,
preferences and knowledge base pages.

## Application Layer

FastAPI provides REST endpoints, authentication,
query understanding, personalization,
semantic retrieval and LLM integration.

## Data Layer

SQLite stores foods, nutrition, recipes,
allergens, user accounts and preferences.

FAISS stores searchable document vectors.
Document metadata connects retrieved vectors
to SQLite food and recipe records.

## AI Workflow

1. User submits a natural language query.
2. JWT authentication identifies the user.
3. Query understanding determines retrieval type.
4. MiniLM generates a 384-dimensional embedding.
5. FAISS retrieves relevant document candidates.
6. Dietary, nutritional and allergen filters
   are applied to relevant recipe candidates.
7. SQLite supplies detailed food and recipe data.
8. Relevant context is included in the LLM prompt.
9. Gemini generates a contextual response.
10. React displays the response and sources.

## Authentication Workflow

Signup -> Argon2 password hashing -> SQLite

Login -> Password verification -> JWT issuance

Authenticated request -> JWT validation ->
User identification -> Authorized operation

## Deployment

Docker Compose runs separate frontend
and backend containers.

The database, model and vector store are
mounted from the host filesystem.

Frontend requests are served through Nginx.
FastAPI runs through Uvicorn.
