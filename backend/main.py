from backend.chat_service import ChatRequest, process_chat
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from contextlib import closing
from backend.database import get_db
from backend.dietary import matches_diet

app = FastAPI(
    title="FoodInsightAI",
    description="AI-powered personalized food and recipe assistant",
    version="1.0.0"
)

# Allow React frontend to communicate with FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "https://foodinsightai-yyqb.vercel.app"
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)
ALLERGEN_WARNING = (
    "Allergen detection is keyword-based and incomplete. "
    "Unflagged recipes are not guaranteed allergy-safe."
)


# 1. Backend health check

@app.get("/")
def home():
    return {
        "project": "FoodInsightAI",
        "status": "running",
        "version": "1.0.0"
    }


# 2. Database statistics

@app.get("/api/stats")
def database_stats():

    tables = [
        "foods", "nutrition", "nutrients",
        "food_categories", "measure_units",
        "food_portions", "recipes", "allergens",
        "recipe_allergens", "users", "user_allergies"
    ]

    with closing(get_db()) as conn:

        stats = {}

        for table in tables:
            stats[table] = conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

        stats["total_records"] = sum(stats.values())

        stats["usable_foods"] = conn.execute("""
            SELECT COUNT(DISTINCT f.fdc_id)
            FROM foods f
            JOIN nutrition n ON f.fdc_id = n.fdc_id
            WHERE f.data_type = 'foundation_food'
        """).fetchone()[0]

    return stats


# 3. Search foods

@app.get("/api/foods")
def search_foods(
    q: str = "",
    limit: int = Query(20, ge=1, le=100)
):

    with closing(get_db()) as conn:

        rows = conn.execute("""
            SELECT f.fdc_id,
                   f.description,
                   c.description AS category
            FROM foods f
            LEFT JOIN food_categories c
                ON f.food_category_id = c.id
            WHERE f.data_type = 'foundation_food'
            AND LOWER(f.description) LIKE ?
            AND EXISTS (
                SELECT 1 FROM nutrition n
                WHERE n.fdc_id = f.fdc_id
            )
            ORDER BY f.description
            LIMIT ?
        """, (f"%{q.lower()}%", limit)).fetchall()

    return {
        "query": q,
        "count": len(rows),
        "foods": [dict(row) for row in rows]
    }


# 4. Food nutrition information

@app.get("/api/foods/{fdc_id}/nutrition")
def food_nutrition(fdc_id: int):

    with closing(get_db()) as conn:

        food = conn.execute("""
            SELECT fdc_id, description
            FROM foods
            WHERE fdc_id = ?
            AND data_type = 'foundation_food'
        """, (fdc_id,)).fetchone()

        if food is None:
            raise HTTPException(
                status_code=404,
                detail="Food not found"
            )

        rows = conn.execute("""
            SELECT nt.nutrient_id,
                   nt.name,
                   n.amount,
                   nt.unit_name AS unit
            FROM nutrition n
            JOIN nutrients nt
                ON n.nutrient_id = nt.nutrient_id
            WHERE n.fdc_id = ?
            ORDER BY nt.name
        """, (fdc_id,)).fetchall()

    return {
        "food": dict(food),
        "source": "USDA FoodData Central",
        "basis": "Per 100 grams of food",
        "nutrients": [dict(row) for row in rows]
    }


# 5. Food portions

@app.get("/api/foods/{fdc_id}/portions")
def food_portions(fdc_id: int):

    with closing(get_db()) as conn:

        rows = conn.execute("""
            SELECT p.amount,
                   u.name AS unit,
                   p.portion_description,
                   p.modifier,
                   p.gram_weight
            FROM food_portions p
            JOIN foods f ON p.fdc_id = f.fdc_id
            LEFT JOIN measure_units u
                ON p.measure_unit_id = u.id
            WHERE p.fdc_id = ?
            AND f.data_type = 'foundation_food'
        """, (fdc_id,)).fetchall()

    return {
        "fdc_id": fdc_id,
        "portions": [dict(row) for row in rows]
    }


# 6. Search recipes with optional filters

@app.get("/api/recipes")
def search_recipes(
    q: str = "",
    max_calories: float | None = Query(None, ge=0),
    min_protein: float | None = Query(None, ge=0),
    exclude_allergens: str = "",
    dietary_preference: str = Query("Not specified", max_length=100),
    limit: int = Query(20, ge=1, le=100)
):

    sql = """
        SELECT r.recipe_id,
               r.name,
               r.category,
               r.calories,
               r.protein,
               r.carbohydrates,
               r.fat,
               r.total_time,
               r.servings,
               r.ingredients,
               r.instructions,
               r.description
        FROM recipes r
        WHERE (
            LOWER(r.name) LIKE ?
            OR LOWER(r.ingredients) LIKE ?
            OR LOWER(r.category) LIKE ?
        )
    """

    term = f"%{q.lower()}%"
    params = [term, term, term]

    if max_calories is not None:
        sql += " AND r.calories <= ?"
        params.append(max_calories)

    if min_protein is not None:
        sql += " AND r.protein >= ?"
        params.append(min_protein)

    excluded = [
        item.strip().lower()
        for item in exclude_allergens.split(",")
        if item.strip()
    ]

    with closing(get_db()) as conn:

        known = {
            row[0].lower()
            for row in conn.execute(
                "SELECT allergen_name FROM allergens"
            )
        }

        if any(item not in known for item in excluded):
            raise HTTPException(
                status_code=400,
                detail="Unknown allergen name"
            )

        if excluded:

            placeholders = ",".join(
                ["?"] * len(excluded)
            )

            sql += f"""
                AND NOT EXISTS (
                    SELECT 1
                    FROM recipe_allergens ra
                    JOIN allergens a
                        ON ra.allergen_id = a.allergen_id
                    WHERE ra.recipe_id = r.recipe_id
                    AND LOWER(a.allergen_name)
                        IN ({placeholders})
                )
            """

            params.extend(excluded)

        sql += " ORDER BY r.name"

        selected = []

        for row in conn.execute(sql, params):

            recipe = dict(row)

            if not matches_diet(recipe, dietary_preference):
                continue

            recipe.pop("ingredients", None)
            recipe.pop("instructions", None)
            recipe.pop("description", None)

            selected.append(recipe)

            if len(selected) >= limit:
                break

        rows = selected

    return {
        "query": q,
        "count": len(rows),
        "excluded_allergens": excluded,
        "dietary_preference": dietary_preference,
        "warning": ALLERGEN_WARNING,
        "nutrition_note": "Dataset-reported values; serving basis not independently verified.",
        "recipes": [dict(row) for row in rows]
    }


# 7. Complete recipe details

@app.get("/api/recipes/{recipe_id}")
def recipe_details(recipe_id: int):

    with closing(get_db()) as conn:

        recipe = conn.execute("""
            SELECT *
            FROM recipes
            WHERE recipe_id = ?
        """, (recipe_id,)).fetchone()

        if recipe is None:
            raise HTTPException(
                status_code=404,
                detail="Recipe not found"
            )

        allergens = conn.execute("""
            SELECT a.allergen_name
            FROM recipe_allergens ra
            JOIN allergens a
                ON ra.allergen_id = a.allergen_id
            WHERE ra.recipe_id = ?
        """, (recipe_id,)).fetchall()

    result = dict(recipe)

    result["potential_allergens"] = [
        row["allergen_name"] for row in allergens
    ]

    result["warning"] = ALLERGEN_WARNING
    result["nutrition_note"] = (
        "Dataset-reported values; serving basis "
        "not independently verified."
    )

    return result


# 8. Available allergens

@app.get("/api/allergens")
def get_allergens():

    with closing(get_db()) as conn:

        rows = conn.execute("""
            SELECT allergen_id, allergen_name
            FROM allergens
            ORDER BY allergen_name
        """).fetchall()

    return [dict(row) for row in rows]







# 11. AI integration endpoint
# Will be connected to RAG and LLM next

from fastapi import Depends
from backend.auth import (
    router as auth_router,
    get_current_user
)

@app.post("/api/chat")
def chat(
    request: ChatRequest,
    user=Depends(get_current_user)
):
    request.user_id = user["user_id"]
    return process_chat(request)

app.include_router(auth_router)
