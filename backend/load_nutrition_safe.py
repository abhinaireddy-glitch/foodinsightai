
import pandas as pd
import sqlite3
import os

INPUT_FILE = "data/processed/usda/nutrients_clean.csv"
DATABASE = "database/foodinsight.db"

if not os.path.exists(INPUT_FILE):
    print("Nutrition CSV file not found.")
    exit()

df = pd.read_csv(INPUT_FILE)

print("Nutrition records found:", len(df))

conn = sqlite3.connect(DATABASE)
cursor = conn.cursor()

cursor.execute("SELECT COUNT(*) FROM nutrition")
existing_records = cursor.fetchone()[0]

if existing_records > 0:
    print("Nutrition table already contains data. Skipping import.")
else:
    df.to_sql("nutrition", conn, if_exists="append", index=False)
    print("Nutrition data loaded successfully.")

cursor.execute("SELECT COUNT(*) FROM nutrition")
print("Total nutrition records:", cursor.fetchone()[0])

conn.close()
