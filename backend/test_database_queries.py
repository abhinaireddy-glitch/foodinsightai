
import sqlite3

DATABASE = "database/foodinsight.db"

with sqlite3.connect(DATABASE) as conn:
    cursor = conn.cursor()

    print("\n===== TEST 1: FOOD DATA TYPES =====")

    cursor.execute("""
        SELECT data_type, COUNT(*)
        FROM foods
        GROUP BY data_type
        ORDER BY COUNT(*) DESC
    """)

    for row in cursor.fetchall():
        print(row)

    print("\n===== TEST 2: FOOD SEARCH =====")

    cursor.execute("""
        SELECT DISTINCT f.fdc_id, f.description
        FROM foods f
        JOIN nutrition n ON f.fdc_id = n.fdc_id
        WHERE LOWER(f.description) LIKE '%apple%'
        AND f.data_type = 'foundation_food'
        LIMIT 5
    """)

    for row in cursor.fetchall():
        print(row)

    print("\n===== TEST 3: NUTRITION SEARCH =====")

    cursor.execute("""
        SELECT f.description, nt.name,
               n.amount, nt.unit_name
        FROM foods f
        JOIN nutrition n ON f.fdc_id = n.fdc_id
        JOIN nutrients nt
            ON n.nutrient_id = nt.nutrient_id
        WHERE LOWER(f.description) LIKE '%apple%'
        AND f.data_type = 'foundation_food'
        AND nt.name IN (
            'Protein',
            'Total lipid (fat)',
            'Carbohydrate, by difference',
            'Energy',
            'Energy (Atwater General Factors)'
        )
        LIMIT 15
    """)

    for row in cursor.fetchall():
        print(row)

    print("\n===== TEST 4: RECIPE SEARCH =====")

    cursor.execute("""
        SELECT name, calories, protein
        FROM recipes
        WHERE LOWER(name) LIKE '%chicken%'
        LIMIT 5
    """)

    for row in cursor.fetchall():
        print(row)

    print("\n===== TEST 5: ALLERGEN SEARCH =====")

    cursor.execute("""
        SELECT r.name, a.allergen_name
        FROM recipes r
        JOIN recipe_allergens ra
            ON r.recipe_id = ra.recipe_id
        JOIN allergens a
            ON ra.allergen_id = a.allergen_id
        LIMIT 10
    """)

    for row in cursor.fetchall():
        print(row)

    print("\n===== TEST 6: PEANUT FILTERING =====")

    cursor.execute("""
        SELECT r.name
        FROM recipes r
        WHERE NOT EXISTS (
            SELECT 1
            FROM recipe_allergens ra
            JOIN allergens a
                ON ra.allergen_id = a.allergen_id
            WHERE ra.recipe_id = r.recipe_id
            AND LOWER(a.allergen_name) = 'peanut'
        )
        LIMIT 5
    """)

    for row in cursor.fetchall():
        print(row)

    print("\n===== TEST 7: ALLERGEN COVERAGE =====")

    cursor.execute("""
        SELECT a.allergen_name, COUNT(ra.recipe_id)
        FROM allergens a
        LEFT JOIN recipe_allergens ra
            ON a.allergen_id = ra.allergen_id
        GROUP BY a.allergen_id, a.allergen_name
    """)

    for row in cursor.fetchall():
        print(row)

    print("\n===== TEST 8: USABLE FOOD RECORDS =====")

    cursor.execute("""
        SELECT COUNT(DISTINCT f.fdc_id)
        FROM foods f
        JOIN nutrition n ON f.fdc_id = n.fdc_id
        WHERE f.data_type = 'foundation_food'
    """)

    print("Foundation foods with nutrition:",
          cursor.fetchone()[0])

print("\nDatabase query testing finished!")

