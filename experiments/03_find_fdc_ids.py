# EXPERIMENT 3: helper to choose the RIGHT USDA item for each food.
# Experiment 2 showed that taking the first search result picks the wrong
# food sometimes (almonds -> almond flour). This lists the top matches so a
# person can choose an exact fdcId to store in data/foods.csv.
#
# Run it from the project folder with:
#   .venv/bin/python experiments/03_find_fdc_ids.py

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
foods = pd.read_csv("data/foods.csv")

for food in foods["food"]:
    params = {"query": food, "dataType": "Foundation,SR Legacy", "pageSize": 6}
    response = requests.get(url, params=params, headers={"X-Api-Key": api_key})
    response.raise_for_status()

    print(f"\n=== {food}")
    for hit in response.json()["foods"]:
        print(f"  {hit['fdcId']:>8}  {hit['dataType']:<11} {hit['description']}")
