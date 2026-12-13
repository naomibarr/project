# EXPERIMENT 2: get EVERY food in data/foods.csv and reshape it into a table.
# Builds on experiment 1. Still rough: one big script, no functions yet.
#
# Run it from the project folder with:
#   .venv/bin/python experiments/02_all_foods_pivot.py

import os

import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("USDA_API_KEY")
if not api_key:
    print("No API key found. Put your key in the .env file first.")
    raise SystemExit(1)

url = "https://api.nal.usda.gov/fdc/v1/foods/search"

# Our hand-made list of foods and their food groups
foods = pd.read_csv("data/foods.csv")
print("Foods to look up:", len(foods))

all_rows = []  # one small DataFrame per food; we'll stack them at the end

for food in foods["food"]:
    params = {"query": food, "dataType": "Foundation,SR Legacy", "pageSize": 1}
    response = requests.get(url, params=params, headers={"X-Api-Key": api_key})
    response.raise_for_status()

    hits = response.json()["foods"]
    if len(hits) == 0:
        print("  no match for", food)
        continue

    best = hits[0]  # assume the first search result is the right food
    print(f"  {food!r:25} -> {best['description']}")

    # Flatten the nested nutrient list into rows (unit 4-1: json_normalize).
    # meta= copies food-level fields onto every nutrient row.
    best["search_term"] = food
    rows = pd.json_normalize(
        best,
        record_path="foodNutrients",
        meta=["search_term", "fdcId", "description"],
    )
    all_rows.append(rows)

# Stack all the foods on top of each other (unit 3-3: concat)
long_df = pd.concat(all_rows, ignore_index=True)
long_df = long_df[["search_term", "fdcId", "description", "nutrientName", "unitName", "value"]]
print("\nLONG shape (one row per food per nutrient):", long_df.shape)
print(long_df.head(8))

# FIX for the first attempt: pivot crashed with "Index contains duplicate
# entries" because "Energy" appears twice per food (once in KCAL, once in kJ).
# Putting the unit in the label makes every food + nutrient pair unique.
# (pivot_table would NOT crash, but it would silently AVERAGE kcal and kJ.)
long_df["nutrient"] = long_df["nutrientName"] + " (" + long_df["unitName"] + ")"

# Reshape: one row per food, one column per nutrient (unit 3-5: pivot)
wide_df = long_df.pivot(index="search_term", columns="nutrient", values="value")
print("\nWIDE shape (one row per food):", wide_df.shape)
print(wide_df.iloc[:, :6])

os.makedirs("cache", exist_ok=True)
wide_df.to_csv("cache/experiment_02_wide.csv")
print("\nSaved cache/experiment_02_wide.csv")
