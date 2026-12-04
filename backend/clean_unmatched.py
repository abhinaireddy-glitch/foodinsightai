
import sqlite3

DATABASE = "database/foodinsight.db"

with sqlite3.connect(DATABASE) as conn:
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM nutrition
        WHERE fdc_id BETWEEN 1757383 AND 1757390
        AND NOT EXISTS (
            SELECT 1 FROM foods
            WHERE foods.fdc_id = nutrition.fdc_id
        )
    """)

    print("Unmatched records removed:", cursor.rowcount)

    cursor.execute("""
        SELECT COUNT(*) FROM nutrition
        WHERE NOT EXISTS (
            SELECT 1 FROM foods
            WHERE foods.fdc_id = nutrition.fdc_id
        )
    """)

    print("Remaining unmatched records:", cursor.fetchone()[0])

    cursor.execute("SELECT COUNT(*) FROM nutrition")
    print("Total nutrition records:", cursor.fetchone()[0])

print("Database cleaning completed successfully!")
