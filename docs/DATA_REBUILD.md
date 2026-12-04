
# FoodInsightAI — Dataset Rebuild Guide

Run all commands from the project root with
the Python 3.11 virtual environment activated.

## 1. Download the datasets

USDA Foundation Foods CSV (April 2026):
https://fdc.nal.usda.gov/download-datasets/

Place these files in data/raw/usda/:

- food.csv
- food_category.csv
- food_nutrient.csv
- food_portion.csv
- measure_unit.csv
- nutrient.csv

Food.com Recipes and Reviews:
https://www.kaggle.com/datasets/irkaal/foodcom-recipes-and-reviews

Subject to applicable dataset terms, download
and extract recipes.csv into data/raw/recipes/.

## 2. Initialize the database

Run these steps only on a fresh installation.
Do not overwrite an existing working database.

    python -c "from pathlib import Path; import sqlite3; Path('database').mkdir(exist_ok=True); sqlite3.connect('database/foodinsight.db').close()"

    python -m backend.database

## 3. Prepare USDA food records

    python -m backend.prepare_foods
    python -m backend.load_foods_safe

## 4. Prepare nutrition records

    python -c "from pathlib import Path; import pandas as pd; p=Path('data/processed/usda'); p.mkdir(parents=True,exist_ok=True); d=pd.read_csv('data/raw/usda/food_nutrient.csv',usecols=['fdc_id','nutrient_id','amount']); d=d.dropna().drop_duplicates(subset=['fdc_id','nutrient_id']); d.to_csv(p/'nutrients_clean.csv',index=False)"

    python -m backend.load_nutrition_safe
    python -m backend.clean_unmatched
    python -m backend.load_nutrients
    python -m backend.load_food_metadata

## 5. Prepare recipes and allergens

    python -m backend.prepare_load_recipes
    python -m backend.update_allergens

The prototype uses the first 10000 recipes.

## 6. Prepare authentication

    python -m backend.migrate_auth

## 7. Download the embedding model

    python -c "from sentence_transformers import SentenceTransformer; m=SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2',device='cpu'); m.save('models/all-MiniLM-L6-v2')"

## 8. Build the FAISS vector store

    python -m backend.build_vector_store

Expected baseline:

- Food records: 87982
- Nutrition records: 170427
- Recipes: 10000
- Nutrient definitions: 477
- Food portions: 10678
- Indexed documents: 10468
- Embedding dimensions: 384

Counts may differ if dataset versions change.

## 9. Validate the database

    python -m backend.test_database_queries

Configure the .env file before authentication tests.

    python -m backend.test_auth

## 10. Start the application

    docker compose up -d --build

Open http://localhost:5173.

## Important notes

Do not use the obsolete loaders that replace
database tables and remove schema constraints.

Raw datasets, private databases, model weights
and derived vector stores are not included
in the source-code distribution.

This reconstruction sequence is based on the
original development workflow. A complete fresh
installation has not yet been independently tested.
