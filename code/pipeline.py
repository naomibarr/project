"""Run the whole pipeline: acquire -> transform -> save.

    python code/pipeline.py             # uses cached API data if available
    python code/pipeline.py --refresh   # ignores the cache and calls the API again

Output: cache/nutrient_density.csv (one row per food), used by the dashboard.
"""

import argparse
import sys

import pandas as pd

from acquire import AcquireError, load_foods
from transform import build_density_table

FOOD_LIST = "data/foods.csv"
OUTPUT = "cache/nutrient_density.csv"
REQUIRED_COLUMNS = {"food", "fdc_id", "food_group"}


def read_food_list(path: str = FOOD_LIST) -> pd.DataFrame:
    """Read and check the hand-made food list before calling the API."""
    foods = pd.read_csv(path)
    missing = REQUIRED_COLUMNS - set(foods.columns)
    if missing:
        raise ValueError(f"{path} is missing column(s): {sorted(missing)}")
    if foods["fdc_id"].isna().any():
        raise ValueError(f"{path} has a food with no fdc_id")
    if foods["fdc_id"].duplicated().any():
        dupes = foods.loc[foods["fdc_id"].duplicated(), "food"].tolist()
        raise ValueError(f"{path} lists the same fdc_id more than once: {dupes}")
    foods["fdc_id"] = foods["fdc_id"].astype(int)
    return foods


def run(refresh: bool = False, output: str = OUTPUT) -> pd.DataFrame:
    food_list = read_food_list()
    raw = load_foods(food_list["fdc_id"].tolist(), refresh=refresh)
    table = build_density_table(raw, food_list)
    table.to_csv(output, index=False)
    print(f"Saved {len(table)} foods to {output}")
    return table


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the whole-food nutrient density table.")
    parser.add_argument("--refresh", action="store_true", help="ignore the cache and call the USDA API")
    args = parser.parse_args()

    try:
        table = run(refresh=args.refresh)
    except (AcquireError, ValueError, FileNotFoundError) as err:
        print(f"Pipeline failed: {err}", file=sys.stderr)
        return 1

    print("\nTop 5 foods by nutrient density score:")
    print(table[["food", "food_group", "calories_kcal", "density_score"]].head().to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
