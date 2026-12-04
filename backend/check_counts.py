import sqlite3

conn = sqlite3.connect("database/foodinsight.db")
cursor = conn.cursor()

tables = ["users", "allergens", "foods", "nutrition", "recipes"]

for table in tables:
    cursor.execute(f"SELECT COUNT(*) FROM {table}")
    print(table, ":", cursor.fetchone()[0], "records")

conn.close()
