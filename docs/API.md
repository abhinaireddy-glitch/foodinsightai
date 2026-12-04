# REST API Reference

Base URL: http://localhost:8000

## General and Knowledge Endpoints

GET /
GET /api/stats
GET /api/foods
GET /api/foods/{fdc_id}/nutrition
GET /api/foods/{fdc_id}/portions
GET /api/recipes
GET /api/recipes/{recipe_id}
GET /api/allergens

## Authentication Endpoints

POST /api/auth/signup
POST /api/auth/login
GET /api/auth/me
PUT /api/auth/preferences

## AI Endpoint

POST /api/chat

The chat, profile and preference endpoints
require an Authorization header:

    Authorization: Bearer YOUR_TOKEN

## Chat Request Example

    {
      "query": "Suggest a high protein vegetarian recipe",
      "dietary_preference": "Vegetarian",
      "exclude_allergens": ["Peanut"],
      "min_protein": 20,
      "document_type": "auto",
      "top_k": 3
    }

The authenticated user ID is assigned server-side.

Public knowledge lookup endpoints do not
require authentication.

The obsolete POST /api/users endpoint
has been removed.

## Interactive API Documentation

http://localhost:8000/docs
