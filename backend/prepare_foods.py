
import pandas as pd
from pathlib import Path

INPUT_FILE = Path("data/raw/usda/food.csv")
OUTPUT_FILE = Path("data/processed/usda/foods_clean.csv")

df = pd.read_csv(INPUT_FILE, low_memory=False)

print("Original food records:", len(df))

columns = [
    "fdc_id",
    "description",
    "food_category_id",
    "data_type",
    "publication_date"
]

df = df[columns]

df = df.dropna(subset=["fdc_id", "description"])
df = df.drop_duplicates(subset=["fdc_id"])
df["description"] = df["description"].str.strip()
df["fdc_id"] = df["fdc_id"].astype(int)

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

df.to_csv(OUTPUT_FILE, index=False)

print("Cleaned food records:", len(df))
print("Food preprocessing completed successfully!")
print("Saved to:", OUTPUT_FILE)
