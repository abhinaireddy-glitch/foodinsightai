
import pandas as pd
import sqlite3
import re
from pathlib import Path

DATABASE = "database/foodinsight.db"
INPUT_FILE = "data/raw/recipes/recipes.csv"
OUTPUT_FILE = "data/processed/recipes/recipes_clean.csv"

RECIPE_LIMIT = 10000

# Map dataset columns to database columns
column_mapping = {
    "RecipeId": "recipe_id",
    "Name": "name",
    "Description": "description",
    "RecipeCategory": "category",
    "Keywords": "keywords",
    "RecipeIngredientQuantities": "ingredient_quantities",
    "RecipeIngredientParts": "ingredients",
    "CookTime": "cook_time",
    "PrepTime": "prep_time",
    "TotalTime": "total_time",
    "Calories": "calories",
    "FatContent": "fat",
    "SaturatedFatContent": "saturated_fat",
    "CholesterolContent": "cholesterol",
    "SodiumContent": "sodium",
    "CarbohydrateContent": "carbohydrates",
    "FiberContent": "fiber",
    "SugarContent": "sugar",
    "ProteinContent": "protein",
    "RecipeServings": "servings",
    "RecipeYield": "recipe_yield",
    "RecipeInstructions": "instructions"
}

print("Reading recipe dataset...")

df = pd.read_csv(
    INPUT_FILE,
    usecols=list(column_mapping.keys()),
    nrows=RECIPE_LIMIT,
    low_memory=False
)

print("Original recipe records:", len(df))

df = df.rename(columns=column_mapping)

# Clean recipe data
df = df.dropna(
    subset=["recipe_id", "name", "ingredients", "instructions"]
)

df = df.drop_duplicates(subset=["recipe_id"])

df["name"] = df["name"].str.strip()
df["recipe_id"] = df["recipe_id"].astype(int)

# Convert nutrition values into numeric format
numeric_columns = [
    "calories", "fat", "saturated_fat",
    "cholesterol", "sodium", "carbohydrates",
    "fiber", "sugar", "protein", "servings"
]

for column in numeric_columns:
    df[column] = pd.to_numeric(
        df[column], errors="coerce"
    )
    df.loc[df[column] < 0, column] = None

# Save processed dataset
Path(OUTPUT_FILE).parent.mkdir(
    parents=True, exist_ok=True
)

df.to_csv(OUTPUT_FILE, index=False)

print("Cleaned recipes:", len(df))
print("Processed dataset saved successfully!")

# Allergen keyword dictionary
allergen_keywords = {
    "Peanut": [
        "peanut", "peanuts", "groundnut"
    ],
    "Milk": [
        "milk", "cheese", "butter", "cream",
        "yogurt", "yoghurt", "paneer",
        "whey", "casein", "ghee", "buttermilk"
    ],
    "Egg": [
        "egg", "eggs", "mayonnaise", "albumin"
    ],
    "Tree Nuts": [
        "almond", "almonds", "cashew", "cashews",
        "walnut", "walnuts", "pistachio",
        "hazelnut", "pecan", "macadamia"
    ],
    "Soy": [
        "soy", "soya", "soybean", "tofu",
        "tempeh", "edamame", "miso"
    ],
    "Wheat": [
        "wheat", "flour", "bread", "pasta",
        "semolina", "bulgur", "couscous"
    ],
    "Fish": [
        "fish", "salmon", "tuna", "cod",
        "sardine", "anchovy", "mackerel", "tilapia"
    ],
    "Shellfish": [
        "shrimp", "prawn", "crab", "lobster",
        "oyster", "mussel", "clam", "scallop"
    ]
}

with sqlite3.connect(DATABASE) as conn:

    conn.execute("PRAGMA foreign_keys = ON")
    cursor = conn.cursor()

    # Load recipes without replacing existing tables
    columns = df.columns.tolist()
    placeholders = ",".join(["?"] * len(columns))

    clean_df = df.astype(object)
    clean_df = clean_df.where(
        pd.notna(clean_df), None
    )

    cursor.executemany(
        f"""
        INSERT OR IGNORE INTO recipes
        ({','.join(columns)})
        VALUES ({placeholders})
        """,
        clean_df.itertuples(index=False, name=None)
    )

    print("Recipes loaded successfully!")

    # Retrieve existing allergen IDs
    cursor.execute("""
        SELECT allergen_id, allergen_name
        FROM allergens
    """)

    allergen_ids = {
        name.lower().strip(): allergen_id
        for allergen_id, name in cursor.fetchall()
    }

    # Compile allergen matching patterns
    patterns = {}

    for allergen, keywords in allergen_keywords.items():
        allergen_id = allergen_ids.get(allergen.lower())

        if allergen_id is not None:
            patterns[allergen_id] = re.compile(
                r"\b(?:" +
                "|".join(re.escape(k) for k in keywords) +
                r")\b",
                re.IGNORECASE
            )
        else:
            print("Missing allergen definition:", allergen)

    # Map recipes to potential allergens
    cursor.execute("""
        SELECT recipe_id, ingredients
        FROM recipes
    """)

    mappings = set()

    for recipe_id, ingredients in cursor.fetchall():
        text = str(ingredients or "")

        for allergen_id, pattern in patterns.items():
            if pattern.search(text):
                mappings.add((recipe_id, allergen_id))

    existing = set(cursor.execute("""
        SELECT recipe_id, allergen_id
        FROM recipe_allergens
    """).fetchall())

    cursor.executemany("""
        INSERT OR IGNORE INTO recipe_allergens
        (recipe_id, allergen_id)
        VALUES (?, ?)
    """, sorted(mappings - existing))

    print("Allergen mapping completed!")

    # Create indexes for faster searches
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_food_description
        ON foods(description)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_nutrition_fdc
        ON nutrition(fdc_id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_recipe_name
        ON recipes(name)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_recipe_category
        ON recipes(category)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_recipe_allergen
        ON recipe_allergens(recipe_id)
    """)

    print("Database indexes created!")

    print("\n----- FINAL DATABASE STATUS -----")

    tables = [
        "foods",
        "nutrition",
        "nutrients",
        "food_categories",
        "measure_units",
        "food_portions",
        "recipes",
        "allergens",
        "recipe_allergens",
        "users",
        "user_allergies"
    ]

    total = 0

    for table in tables:
        count = cursor.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        total += count
        print(f"{table}: {count}")

    print("Total database records:", total)

    print("Integrity check:", cursor.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0])

    print("Foreign key violations:", len(cursor.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()))

print("\nRecipe processing completed successfully!")
