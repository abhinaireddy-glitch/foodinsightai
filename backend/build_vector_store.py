
import sqlite3
import json
import numpy as np
import faiss
import torch

from pathlib import Path
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE = BASE_DIR / "database" / "foodinsight.db"
MODEL_PATH = BASE_DIR / "models" / "all-MiniLM-L6-v2"
VECTOR_DIR = BASE_DIR / "vector_store"
EMBEDDING_DIR = BASE_DIR / "embeddings"

VECTOR_DIR.mkdir(parents=True, exist_ok=True)
EMBEDDING_DIR.mkdir(parents=True, exist_ok=True)

# Limit CPU threads to reduce excessive resource usage
torch.set_num_threads(4)

print("Loading pretrained embedding model...")

model = SentenceTransformer(
    str(MODEL_PATH),
    device="cpu"
)

documents = []


def clean_text(value):
    return str(value) if value is not None else ""


# Retrieve food and recipe knowledge from SQLite

with sqlite3.connect(DATABASE) as conn:

    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    print("Retrieving foundation foods...")

    foods = cursor.execute("""
        SELECT f.fdc_id,
               f.description,
               c.description AS category
        FROM foods f
        LEFT JOIN food_categories c
            ON f.food_category_id = c.id
        WHERE f.data_type = 'foundation_food'
        AND EXISTS (
            SELECT 1 FROM nutrition n
            WHERE n.fdc_id = f.fdc_id
        )
        ORDER BY f.fdc_id
    """).fetchall()

    for food in foods:

        nutrients = cursor.execute("""
            SELECT nt.name, n.amount, nt.unit_name
            FROM nutrition n
            JOIN nutrients nt
                ON n.nutrient_id = nt.nutrient_id
            WHERE n.fdc_id = ?
            AND n.amount IS NOT NULL
            AND (
                nt.name IN (
                    'Protein',
                    'Total lipid (fat)',
                    'Carbohydrate, by difference',
                    'Fiber, total dietary',
                    'Calcium, Ca',
                    'Iron, Fe',
                    'Vitamin C, total ascorbic acid'
                )
                OR (
                    nt.name IN (
                        'Energy',
                        'Energy (Atwater General Factors)'
                    )
                    AND UPPER(nt.unit_name) = 'KCAL'
                )
            )
        """, (food["fdc_id"],)).fetchall()

        nutrition_text = "; ".join(
            f"{n['name']}: {n['amount']} {n['unit_name']}"
            for n in nutrients
        )

        text = (
            f"Food: {food['description']}. "
            f"Category: {clean_text(food['category'])}. "
            f"Nutrition per 100 grams: {nutrition_text}."
        )

        documents.append({
            "type": "food",
            "id": food["fdc_id"],
            "title": food["description"],
            "source": "USDA FoodData Central",
            "text": text
        })

    print("Food documents:", len(foods))

    print("Retrieving recipes...")

    recipes = cursor.execute("""
        SELECT recipe_id, name, description,
               category, ingredients, calories,
               protein, carbohydrates, fat
        FROM recipes
        ORDER BY recipe_id
    """).fetchall()

    for recipe in recipes:

        allergens = cursor.execute("""
            SELECT a.allergen_name
            FROM recipe_allergens ra
            JOIN allergens a
                ON ra.allergen_id = a.allergen_id
            WHERE ra.recipe_id = ?
        """, (recipe["recipe_id"],)).fetchall()

        allergen_names = [
            row["allergen_name"]
            for row in allergens
        ]

        text = (
            f"Recipe: {recipe['name']}. "
            f"Category: {clean_text(recipe['category'])}. "
            f"Ingredients: {clean_text(recipe['ingredients'])}. "
            f"Description: {clean_text(recipe['description'])}. "
            f"Reported calories: {recipe['calories']}. "
            f"Protein: {recipe['protein']} grams. "
            f"Carbohydrates: {recipe['carbohydrates']} grams. "
            f"Fat: {recipe['fat']} grams."
        )

        documents.append({
            "type": "recipe",
            "id": recipe["recipe_id"],
            "title": recipe["name"],
            "source": "Food.com Recipes",
            "potential_allergens": allergen_names,
            "text": text
        })

    print("Recipe documents:", len(recipes))


print("Total knowledge documents:", len(documents))

# Generate embeddings

texts = [document["text"] for document in documents]

print("\nGenerating embeddings...")
print("This may take several minutes on CPU.")

embeddings = model.encode(
    texts,
    batch_size=16,
    show_progress_bar=True,
    convert_to_numpy=True,
    normalize_embeddings=True
)

embeddings = np.ascontiguousarray(
    embeddings,
    dtype=np.float32
)

print("Embedding matrix shape:", embeddings.shape)

# Save embedding matrix

np.save(
    EMBEDDING_DIR / "food_recipe_embeddings.npy",
    embeddings
)

print("Embeddings saved successfully!")

# Create FAISS index
# Inner product on normalized vectors gives cosine similarity

dimension = embeddings.shape[1]

index = faiss.IndexFlatIP(dimension)

index.add(embeddings)

faiss.write_index(
    index,
    str(VECTOR_DIR / "food_recipe.index")
)

# Save metadata in the same order as the vectors

with open(
    VECTOR_DIR / "documents.json",
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        documents,
        file,
        ensure_ascii=False,
        indent=2
    )

print("\n===== VECTOR STORE STATUS =====")
print("Vector dimensions:", dimension)
print("Total indexed vectors:", index.ntotal)
print("Metadata documents:", len(documents))

assert index.ntotal == len(documents)

# Test semantic retrieval

query = "chicken recipe with rice"

query_vector = model.encode(
    [query],
    convert_to_numpy=True,
    normalize_embeddings=True
).astype(np.float32)

scores, indices = index.search(query_vector, 5)

print("\n===== SEMANTIC SEARCH TEST =====")
print("Query:", query)

for score, idx in zip(scores[0], indices[0]):

    if idx < 0:
        continue

    document = documents[idx]

    print(
        f"{document['title']} | "
        f"Type: {document['type']} | "
        f"Similarity: {score:.4f}"
    )

print("\nFAISS vector store created successfully!")
