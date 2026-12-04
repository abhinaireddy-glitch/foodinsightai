
import pandas as pd
import sqlite3

DATABASE = "database/foodinsight.db"
INPUT_FILE = "data/raw/usda/nutrient.csv"

df = pd.read_csv(INPUT_FILE)

df = df[["id", "name", "unit_name"]]
df = df.rename(columns={"id": "nutrient_id"})
df = df.dropna(subset=["nutrient_id", "name", "unit_name"])
df = df.drop_duplicates(subset=["nutrient_id"])

print("Nutrient definitions found:", len(df))

with sqlite3.connect(DATABASE) as conn:
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS nutrients (
            nutrient_id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            unit_name TEXT NOT NULL
        )
    """)

    cursor.executemany("""
        INSERT OR IGNORE INTO nutrients
        (nutrient_id, name, unit_name)
        VALUES (?, ?, ?)
    """, df.itertuples(index=False, name=None))

    cursor.execute("SELECT COUNT(*) FROM nutrients")
    print("Total nutrient definitions:", cursor.fetchone()[0])

    cursor.execute("""
        SELECT COUNT(*)
        FROM nutrition n
        LEFT JOIN nutrients nt
        ON n.nutrient_id = nt.nutrient_id
        WHERE nt.nutrient_id IS NULL
    """)

    print("Unmatched nutrient records:", cursor.fetchone()[0])

print("Nutrient definitions loaded successfully!")
