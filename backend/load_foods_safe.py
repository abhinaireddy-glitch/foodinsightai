
import pandas as pd
import sqlite3
from pathlib import Path

INPUT_FILE = Path("data/processed/usda/foods_clean.csv")
DATABASE = Path("database/foodinsight.db")

if not INPUT_FILE.exists() or not DATABASE.exists():
    raise FileNotFoundError("CSV or database file not found.")

df = pd.read_csv(INPUT_FILE)

print("Food records found:", len(df))

with sqlite3.connect(DATABASE) as conn:
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM foods")
    existing_records = cursor.fetchone()[0]

    if existing_records > 0:
        print("Food table already contains data. Skipping import.")
    else:
        df.to_sql("foods", conn, if_exists="append", index=False)
        print("Food data loaded successfully!")

    cursor.execute("SELECT COUNT(*) FROM foods")
    print("Total food records:", cursor.fetchone()[0])

    cursor.execute("""
        SELECT COUNT(*)
        FROM nutrition n
        LEFT JOIN foods f ON n.fdc_id = f.fdc_id
        WHERE f.fdc_id IS NULL
    """)

    print("Unmatched nutrition records:", cursor.fetchone()[0])
