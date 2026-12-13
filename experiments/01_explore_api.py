# EXPERIMENT 1: first try at talking to the USDA FoodData Central API.
# Goal: search for ONE food and look at what the JSON response looks like.
# This is intentionally rough. It is the "early attempt" for the project history.
#
# Run it from the project folder with:
#   .venv/bin/python experiments/01_explore_api.py

import os
import json

import requests
from dotenv import load_dotenv

# Read USDA_API_KEY from the .env file so the key never appears in code
load_dotenv()
api_key = os.getenv("USDA_API_KEY")
if not api_key:
    print("No API key found. Put your key in the .env file first.")
    raise SystemExit(1)

url = "https://api.nal.usda.gov/fdc/v1/foods/search"

# Query-string parameters (course unit 4-1: params=)
params = {
    "query": "spinach raw",
    "dataType": "Foundation,SR Legacy",  # whole foods, not branded products
    "pageSize": 3,
}

# The key goes in a header instead of the URL (unit 4-1: X-API-KEY header)
response = requests.get(url, params=params, headers={"X-Api-Key": api_key})
response.raise_for_status()  # stop with an error if the status code is 4xx/5xx

data = response.json()

print("Top-level keys:", list(data.keys()))
print("Total hits:", data["totalHits"])

for food in data["foods"]:
    print("\n---", food["fdcId"], food["description"], "|", food["dataType"])
    print("Number of nutrients:", len(food["foodNutrients"]))

# Look at the first few nutrients of the first result to see their shape
first = data["foods"][0]
print("\nFirst 5 nutrients of", first["description"])
print(json.dumps(first["foodNutrients"][:5], indent=2))
