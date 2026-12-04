import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_PATH = BASE_DIR / "database" / "foodinsight.db"


def get_db():

    if not DATABASE_PATH.exists():
        raise FileNotFoundError(
            f"Database not found: {DATABASE_PATH}"
        )

    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row

    conn.execute("PRAGMA foreign_keys = ON")

    return conn


def create_tables():

    conn = get_db()
    cursor = conn.cursor()

    # Users
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL
        )
    """)

    # Allergens
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS allergens (
            allergen_id INTEGER PRIMARY KEY AUTOINCREMENT,
            allergen_name TEXT NOT NULL UNIQUE,
            keywords TEXT
        )
    """)

    # User allergies
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_allergies (
            user_id INTEGER,
            allergen_id INTEGER,
            PRIMARY KEY (user_id, allergen_id),
            FOREIGN KEY (user_id) REFERENCES users(user_id),
            FOREIGN KEY (allergen_id) REFERENCES allergens(allergen_id)
        )
    """)

    # USDA foods
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS foods (
            fdc_id INTEGER PRIMARY KEY,
            description TEXT,
            food_category_id INTEGER,
            data_type TEXT,
            publication_date TEXT
        )
    """)

    # Nutrient information
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS nutrition (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fdc_id INTEGER,
            nutrient_id INTEGER,
            amount REAL,
            FOREIGN KEY (fdc_id) REFERENCES foods(fdc_id)
        )
    """)

    # Recipes
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS recipes (
            recipe_id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT,
            category TEXT,
            keywords TEXT,
            ingredient_quantities TEXT,
            ingredients TEXT,
            cook_time TEXT,
            prep_time TEXT,
            total_time TEXT,
            calories REAL,
            fat REAL,
            saturated_fat REAL,
            cholesterol REAL,
            sodium REAL,
            carbohydrates REAL,
            fiber REAL,
            sugar REAL,
            protein REAL,
            servings TEXT,
            recipe_yield TEXT,
            instructions TEXT
        )
    """)

    # Recipe allergens
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS recipe_allergens (
            recipe_id INTEGER,
            allergen_id INTEGER,
            PRIMARY KEY (recipe_id, allergen_id),
            FOREIGN KEY (recipe_id) REFERENCES recipes(recipe_id),
            FOREIGN KEY (allergen_id) REFERENCES allergens(allergen_id)
        )
    """)

    # Insert basic allergen knowledge
    allergens = [
        ("Peanut", "peanut,peanuts,peanut butter"),
        ("Milk", "milk,butter,cream,cheese,yogurt"),
        ("Egg", "egg,eggs"),
        ("Tree Nuts", "almond,cashew,walnut,pistachio,hazelnut"),
        ("Soy", "soy,soybean,tofu,soy sauce"),
        ("Wheat", "wheat,flour,bread,pasta"),
        ("Fish", "fish,salmon,tuna,cod"),
        ("Shellfish", "shrimp,prawn,crab,lobster")
    ]

    cursor.executemany("""
        INSERT OR IGNORE INTO allergens
        (allergen_name, keywords)
        VALUES (?, ?)
    """, allergens)

    conn.commit()
    conn.close()

    print("Database tables created successfully.")
    print("Allergen data inserted successfully.")


if __name__ == "__main__":
    create_tables()
