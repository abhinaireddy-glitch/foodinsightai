from backend.dietary import resolve_diet
import re

from typing import Literal
from fastapi import HTTPException
from pydantic import BaseModel, Field

from backend.rag import (
    semantic_search,
    build_prompt,
    get_user_allergies,
    ALLERGEN_WARNING
)

from backend.llm import generate_answer, LLMError, MODEL


class ChatRequest(BaseModel):

    query: str = Field(min_length=1, max_length=2000)

    user_id: int | None = Field(default=None, ge=1)

    dietary_preference: str = Field(
        default="Not specified",
        max_length=100
    )

    exclude_allergens: list[str] = Field(
        default_factory=list,
        max_length=20
    )

    max_calories: float | None = Field(
        default=None,
        ge=0
    )

    min_protein: float | None = Field(
        default=None,
        ge=0
    )

    document_type: Literal["food", "recipe", "auto"] = "auto"

    top_k: int = Field(default=5, ge=1, le=10)


def detect_query_type(query):

    query = query.lower()

    recipe_words = [
        "recipe",
        "cook",
        "prepare",
        "dish",
        "meal",
        "breakfast",
        "lunch",
        "dinner",
        "substitute",
        "ingredients"
    ]

    nutrition_words = [
        "nutrition",
        "nutritional",
        "vitamin",
        "minerals",
        "nutrients",
        "calories",
        "protein",
        "carbohydrates",
        "fiber"
    ]

    if re.search(
        r"\b(high[- ]protein|low[- ]calorie|"
        r"high[- ]fiber|low[- ]carb)\b",
        query
    ) and not re.search(
        r"\b(how much|nutrition in|nutrition of|"
        r"nutritional value)\b",
        query
    ):
        return "recipe"

    if any(word in query for word in recipe_words):
        return "recipe"

    if any(word in query for word in nutrition_words):
        return "food"

    return None


def detect_allergies(query):

    patterns = {
        "Peanut": r"\bpeanuts?\b",
        "Milk": r"\b(milk|dairy)\b",
        "Egg": r"\beggs?\b",
        "Tree Nuts": r"\b(tree nuts?|almonds?|cashews?|walnuts?)\b",
        "Soy": r"\b(soy|soya)\b",
        "Wheat": r"\bwheat\b",
        "Fish": r"\bfish\b",
        "Shellfish": r"\b(shellfish|shrimp|prawns?|crab)\b"
    }

    query = query.lower()

    detected = []

    for allergen, pattern in patterns.items():

        exclusion = (
            r"(?:allergic to|allergy to|without|avoid|no)"
            r"\s+(?:any\s+)?"
            + pattern
        )

        free_pattern = pattern + r"[- ]free\b"

        if (
            re.search(exclusion, query)
            or re.search(free_pattern, query)
        ):
            detected.append(allergen)

    return detected


def process_chat(request: ChatRequest):

    query = request.query.strip()
    greetings = {
        "hi", "hello", "hey", "good morning",
        "good afternoon", "good evening",
        "hey there", "hello there"
    }

    if query.lower().strip(" !?.") in greetings:
        return {
            "query": query,
            "answer": (
                "Hello! Welcome to FoodInsightAI! 🌿\n\n"
                "I am your personalized food assistant.\n\n"
                "I can help you with:\n\n"
                "- Personalized recipe recommendations\n"
                "- Nutritional information\n"
                "- Ingredient substitutions\n"
                "- High-protein meals\n"
                "- Dietary preferences and allergen filtering\n\n"
                "What would you like to explore today?"
            ),
            "sources": [],
            "model": MODEL,
            "status": "success",
            "personalization": {
                "dietary_preference": request.dietary_preference,
                "excluded_allergens": request.exclude_allergens,
                "max_calories": request.max_calories,
                "min_protein": request.min_protein
            },
            "warning": None
        }
    if not query:
        raise HTTPException(
            status_code=400,
            detail="Query cannot be empty."
        )

    try:

        document_type = request.document_type

        if document_type == "auto":
            document_type = detect_query_type(query)

        allergies = set(request.exclude_allergens)

        allergies.update(
            detect_allergies(query)
        )

        allergies.update(
            get_user_allergies(request.user_id)
        )

        
        allergies = sorted(allergies)

        dietary_preference = resolve_diet(
            query,
            request.dietary_preference
        )

        min_protein = request.min_protein
        max_calories = request.max_calories

        if document_type is None and (
            allergies
            or min_protein is not None
            or max_calories is not None
            or dietary_preference.lower()
            in ("vegetarian", "vegan")
        ):
            document_type = "recipe"

        if document_type == "recipe":
            if (
                min_protein is None
                and (
                    re.search(
                        r"high[- ]protein",
                        query.lower()
                    )
                    or dietary_preference.lower() == "high protein"
                )
            ):
                min_protein = 20

        retrieval_allergies = (
            [] if document_type == "food" else allergies
        )

        retrieval_calories = (
            None if document_type == "food" else max_calories
        )

        retrieval_protein = (
            None if document_type == "food" else min_protein
        )

        results = semantic_search(
            query=query,
            top_k=request.top_k,
            document_type=document_type,
            exclude_allergens=retrieval_allergies,
            max_calories=retrieval_calories,
            min_protein=retrieval_protein,
            dietary_preference=dietary_preference
        )

        sources = [
            {
                "source_number": number,
                "id": result["id"],
                "title": result["title"],
                "type": result["type"],
                "source": result["source"],
                "similarity": result["similarity"]
            }
            for number, result in enumerate(
                results, start=1
            )
        ]



        if not results:

            return {
                "query": query,
                "answer": (
                    "No matching records were found "
                    "for your selected filters. "
                    "Try adjusting your search."
                ),
                "sources": [],
                "model": MODEL,
                "status": "no_matches",
                "warning": ALLERGEN_WARNING
            }

        prompt = build_prompt(
            query=query,
            results=results,
            dietary_preference=dietary_preference,
            allergies=allergies
        )

        prompt += """

ADDITIONAL RULES:

- Describe recipe nutrition only as dataset-reported values.
- Do not claim values are per serving or for the entire recipe.
- Never invent nutrition values for generated modifications.
- If sources are unrelated to the requested dish, say so.
- Do not present unrelated recipes as matching recommendations.
- Food nutrition records do not establish allergy safety.
- Cite only sources actually provided.
- Never invent source numbers.
- Do not recommend ingredients conflicting with
  the user's stated allergies.
- Dietary preferences must be respected.
- If dietary suitability cannot be verified,
  explicitly say so.
- Clearly label generated recipe modifications.
- Do not claim that keyword filtering guarantees safety.
"""

        if retrieval_protein is not None:
            prompt += (
                "\nMinimum dataset-reported protein target: "
                + str(retrieval_protein)
                + " grams. This is a search filter, not a "
                "verified per-serving nutrition claim."
            )

        answer = generate_answer(prompt)

        return {
            "query": query,
            "answer": answer,
            "sources": sources,
            "model": MODEL,
            "status": "success",
            "personalization": {
                "dietary_preference": dietary_preference,
                "excluded_allergens": allergies,
                "max_calories": retrieval_calories,
                "min_protein": retrieval_protein
            },
            "warning": ALLERGEN_WARNING
        }

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from None

    except LLMError as error:

        raise HTTPException(
            status_code=503,
            detail=str(error)
        ) from None
