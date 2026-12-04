
import pandas as pd
import sqlite3

DATABASE = "database/foodinsight.db"
RAW_PATH = "data/raw/usda/"

categories = pd.read_csv(RAW_PATH + "food_category.csv")
units = pd.read_csv(RAW_PATH + "measure_unit.csv")
portions = pd.read_csv(RAW_PATH + "food_portion.csv")

with sqlite3.connect(DATABASE) as conn:
    cursor = conn.cursor()

    # Create food categories table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS food_categories (
            id INTEGER PRIMARY KEY,
            code TEXT,
            description TEXT
        )
    """)

    # Create measurement units table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS measure_units (
            id INTEGER PRIMARY KEY,
            name TEXT
        )
    """)

    # Create food portions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS food_portions (
            id INTEGER PRIMARY KEY,
            fdc_id INTEGER NOT NULL,
            amount REAL,
            measure_unit_id INTEGER,
            portion_description TEXT,
            modifier TEXT,
            gram_weight REAL,
            FOREIGN KEY (fdc_id) REFERENCES foods(fdc_id),
            FOREIGN KEY (measure_unit_id)
                REFERENCES measure_units(id)
        )
    """)

    cursor.execute("PRAGMA foreign_keys = ON")

    # Load food categories
    cursor.executemany("""
        INSERT OR IGNORE INTO food_categories
        (id, code, description)
        VALUES (?, ?, ?)
    """, categories[["id", "code", "description"]]
        .itertuples(index=False, name=None))

    # Load measurement units
    cursor.executemany("""
        INSERT OR IGNORE INTO measure_units
        (id, name)
        VALUES (?, ?)
    """, units[["id", "name"]]
        .itertuples(index=False, name=None))

    # Get valid food and measurement IDs
    valid_foods = {
        row[0] for row in cursor.execute(
            "SELECT fdc_id FROM foods"
        )
    }

    valid_units = {
        row[0] for row in cursor.execute(
            "SELECT id FROM measure_units"
        )
    }

    # Clean food portions
    original_count = len(portions)

    portions = portions[
        portions["fdc_id"].isin(valid_foods)
    ]

    portions = portions[
        portions["measure_unit_id"].isin(valid_units)
        | portions["measure_unit_id"].isna()
    ]

    portions = portions.dropna(
        subset=["id", "fdc_id", "gram_weight"]
    )

    portions = portions[portions["gram_weight"] > 0]

    columns = [
        "id",
        "fdc_id",
        "amount",
        "measure_unit_id",
        "portion_description",
        "modifier",
        "gram_weight"
    ]

    portions = portions[columns]
    portions = portions.astype(object)
    portions = portions.where(pd.notna(portions), None)

    # Load food portions
    cursor.executemany("""
        INSERT OR IGNORE INTO food_portions
        (id, fdc_id, amount, measure_unit_id,
         portion_description, modifier, gram_weight)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, portions.itertuples(index=False, name=None))

    # Display final counts
    for table in [
        "food_categories",
        "measure_units",
        "food_portions"
    ]:
        count = cursor.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        print(f"{table}: {count} records")

    print("Original portion records:", original_count)
    print("Valid portion records:", len(portions))
    print("Excluded portions:", original_count - len(portions))

print("Food metadata loaded successfully!")
