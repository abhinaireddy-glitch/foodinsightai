
import re
from contextlib import closing
from backend.database import get_db

PATTERNS = {
    "Peanut": r"\b(peanuts?|groundnuts?|arachis)\b",

    "Milk": r"\b(milk|cheese|butter|cream|yogurt|"
            r"yoghurt|paneer|ghee|whey|casein|curd)\b",

    "Egg": r"\b(eggs?|mayonnaise|albumen|albumin)\b",

    "Tree Nuts": r"\b(almonds?|cashews?|walnuts?|"
                 r"pecans?|pistachios?|hazelnuts?|"
                 r"macadamias?|brazil nuts?|"
                 r"pine nuts?)\b",

    "Soy": r"\b(soy|soya|soybeans?|tofu|"
           r"tempeh|edamame|miso|tamari)\b",

    "Wheat": r"\b(wheat|flour|bread|breadcrumbs?|"
             r"semolina|bulgur|couscous|seitan)\b",

    "Fish": r"\b(fish|salmon|tuna|cod|"
            r"anchov(?:y|ies)|sardines?|"
            r"trout|tilapia|mackerel|haddock)\b",

    "Shellfish": r"\b(shellfish|shrimp|prawns?|"
                 r"crabs?|lobsters?|oysters?|"
                 r"mussels?|clams?|scallops?|"
                 r"squid|octopus)\b"
}


def update_allergens():

    with closing(get_db()) as conn:

        before = conn.execute(
            "SELECT COUNT(*) FROM recipe_allergens"
        ).fetchone()[0]

        allergen_ids = {
            row["allergen_name"]: row["allergen_id"]
            for row in conn.execute(
                "SELECT allergen_id, allergen_name FROM allergens"
            )
        }

        recipes = conn.execute("""
            SELECT recipe_id, name, ingredients,
                   instructions, description
            FROM recipes
        """).fetchall()

        mappings = []

        for recipe in recipes:

            text = " ".join(
                str(recipe[field] or "")
                for field in (
                    "name",
                    "ingredients",
                    "instructions",
                    "description"
                )
            )

            for allergen, pattern in PATTERNS.items():

                if re.search(pattern, text, re.IGNORECASE):

                    mappings.append((
                        recipe["recipe_id"],
                        allergen_ids[allergen]
                    ))

        with conn:

            conn.executemany("""
                INSERT OR IGNORE INTO recipe_allergens
                (recipe_id, allergen_id)
                VALUES (?, ?)
            """, mappings)

            integrity = conn.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0]

            violations = conn.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()

            if integrity != "ok" or violations:
                raise RuntimeError(
                    "Database validation failed"
                )

        after = conn.execute(
            "SELECT COUNT(*) FROM recipe_allergens"
        ).fetchone()[0]

        print("\n===== ALLERGEN UPDATE =====")
        print("Recipes scanned:", len(recipes))
        print("Previous mappings:", before)
        print("Updated mappings:", after)
        print("New mappings:", after - before)
        print("Integrity check:", integrity)
        print("Foreign key violations:", len(violations))

        print("\n===== ALLERGEN COVERAGE =====")

        rows = conn.execute("""
            SELECT a.allergen_name,
                   COUNT(ra.recipe_id) AS total
            FROM allergens a
            LEFT JOIN recipe_allergens ra
                ON a.allergen_id = ra.allergen_id
            GROUP BY a.allergen_id
            ORDER BY a.allergen_name
        """).fetchall()

        for row in rows:
            print(row["allergen_name"], ":", row["total"])

        print("\nALLERGEN UPDATE COMPLETED")


if __name__ == "__main__":
    update_allergens()
