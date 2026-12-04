import sqlite3

conn = sqlite3.connect("database/foodinsight.db")

print("Tables:")

tables = conn.execute(
    "SELECT name FROM sqlite_master WHERE type='table'"
).fetchall()

for table in tables:
    print("-", table[0])

print("\nAllergens:")

allergens = conn.execute(
    "SELECT allergen_id, allergen_name FROM allergens"
).fetchall()

for allergen in allergens:
    print("-", allergen)

conn.close()