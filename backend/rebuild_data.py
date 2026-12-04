
import os
import sys
import sqlite3
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)

DATABASE = ROOT / "database" / "foodinsight.db"

required_files = [
    "data/raw/usda/food.csv",
    "data/raw/usda/food_category.csv",
    "data/raw/usda/food_nutrient.csv",
    "data/raw/usda/food_portion.csv",
    "data/raw/usda/measure_unit.csv",
    "data/raw/usda/nutrient.csv",
    "data/raw/recipes/recipes.csv",
]

def run_module(module):
    print("\n" + "=" * 55, flush=True)
    print("Running:", module, flush=True)
    print("=" * 55, flush=True)

    subprocess.run(
        [sys.executable, "-m", module],
        cwd=ROOT,
        check=True
    )

def main():
    print("FoodInsightAI - Automated Data Preparation")

    # Protect existing databases.
    if DATABASE.exists():
        raise SystemExit(
            "An existing database was detected.\n"
            "Rebuild stopped to protect your data.\n"
            "Use this script on a fresh installation."
        )

    missing = [
        name for name in required_files
        if not (ROOT / name).is_file()
    ]

    if missing:
        print("\nMissing dataset files:")
        for name in missing:
            print(" -", name)

        raise SystemExit(
            "\nDownload the datasets first.\n"
            "See docs/DATA_REBUILD.md."
        )

    import pandas as pd

    for folder in [
        "database",
        "data/processed/usda",
        "data/processed/recipes",
        "models",
        "embeddings",
        "vector_store",
    ]:
        (ROOT / folder).mkdir(
            parents=True,
            exist_ok=True
        )

    # Initialize database.
    sqlite3.connect(DATABASE).close()

    run_module("backend.database")

    # Prepare food records.
    run_module("backend.prepare_foods")
    run_module("backend.load_foods_safe")

    # Prepare nutrition records.
    print("\nPreparing nutrition records...")

    df = pd.read_csv(
        ROOT / "data/raw/usda/food_nutrient.csv",
        usecols=["fdc_id", "nutrient_id", "amount"]
    )

    df = df.dropna().drop_duplicates(
        subset=["fdc_id", "nutrient_id"]
    )

    df.to_csv(
        ROOT / "data/processed/usda/nutrients_clean.csv",
        index=False
    )

    print("Cleaned nutrition records:", len(df))

    run_module("backend.load_nutrition_safe")
    run_module("backend.clean_unmatched")
    run_module("backend.load_nutrients")
    run_module("backend.load_food_metadata")

    # Prepare recipes.
    run_module("backend.prepare_load_recipes")
    run_module("backend.update_allergens")

    # Prepare authentication.
    run_module("backend.migrate_auth")

    # Validate database.
    print("\nValidating database...")

    with sqlite3.connect(DATABASE) as conn:
        integrity = conn.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        violations = conn.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        if integrity != "ok" or violations:
            raise RuntimeError(
                "Database integrity validation failed."
            )

        for table in [
            "foods",
            "nutrition",
            "nutrients",
            "recipes",
            "recipe_allergens"
        ]:
            count = conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            print(f"{table}: {count}")

            if count == 0:
                raise RuntimeError(
                    f"Empty required table: {table}"
                )

    # Download embedding model.
    print("\nPreparing embedding model...")

    from sentence_transformers import SentenceTransformer

    model_path = ROOT / "models/all-MiniLM-L6-v2"

    if not (model_path / "config.json").exists():
        model = SentenceTransformer(
            "sentence-transformers/all-MiniLM-L6-v2",
            device="cpu"
        )

        model.save(str(model_path))
        del model

    # Build vector store.
    run_module("backend.build_vector_store")

    for name in [
        "vector_store/food_recipe.index",
        "vector_store/documents.json"
    ]:
        if not (ROOT / name).is_file():
            raise RuntimeError(
                f"Missing generated asset: {name}"
            )

    print("\n" + "=" * 55)
    print("DATA PREPARATION COMPLETED")
    print("Database integrity: PASSED")
    print("Foreign key validation: PASSED")
    print("Model and vector store: AVAILABLE")
    print("=" * 55)
    print("Configure your .env file.")
    print("Then run START_LOCAL.bat or START_DOCKER.bat.")

if __name__ == "__main__":
    main()
