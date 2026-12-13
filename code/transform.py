"""Step 2 of the pipeline: TRANSFORM raw USDA JSON into a nutrient-density table.

Course concepts: json_normalize (4-1), filtering and renaming (3-1),
groupby + pivot to reshape long -> wide (3-5), merge (3-3),
string handling (3-6), and handling missing values (NaN).
"""

import pandas as pd

# USDA nutrient number -> our column name.
# We match on the NUMBER, not the name: names repeat across units
# ("Energy" is both KCAL and kJ), which is what broke the pivot in experiment 2.
NUTRIENTS = {
    "208": "calories_kcal",
    "203": "protein_g",
    "291": "fiber_g",
    "303": "iron_mg",
    "301": "calcium_mg",
    "304": "magnesium_mg",
    "306": "potassium_mg",
    "401": "vitamin_c_mg",
    "435": "folate_ug",
    "320": "vitamin_a_ug",
    # Omega-3 is reported in pieces; these three are ADDED together below.
    "619": "omega3_g",  # 18:3 fatty acids (mostly ALA, the plant omega-3)
    "629": "omega3_g",  # EPA (fish)
    "621": "omega3_g",  # DHA (fish)
}

# Adult Daily Values (FDA). Omega-3 has no official DV, so we use the
# 1.6 g/day Adequate Intake for ALA as a reference point.
DAILY_VALUES = {
    "protein_g": 50,
    "fiber_g": 28,
    "iron_mg": 18,
    "calcium_mg": 1300,
    "magnesium_mg": 420,
    "potassium_mg": 4700,
    "vitamin_c_mg": 90,
    "folate_ug": 400,
    "vitamin_a_ug": 900,
    "omega3_g": 1.6,
}


def flatten_nutrients(foods: list[dict]) -> pd.DataFrame:
    """Turn nested JSON (foods -> list of nutrients) into a LONG table: one row per food per nutrient."""
    long_df = pd.json_normalize(foods, record_path="foodNutrients", meta=["fdcId", "description"])
    long_df = long_df.rename(columns={"fdcId": "fdc_id"})
    return long_df[["fdc_id", "description", "number", "amount"]]


def select_nutrients(long_df: pd.DataFrame) -> pd.DataFrame:
    """Keep only the nutrients we care about and give them clean column names."""
    keep = long_df[long_df["number"].isin(NUTRIENTS.keys())].copy()
    keep["nutrient"] = keep["number"].map(NUTRIENTS)
    return keep.dropna(subset=["amount"])


def to_wide(long_df: pd.DataFrame) -> pd.DataFrame:
    """Reshape LONG -> WIDE: one row per food, one column per nutrient.

    groupby + sum first, so the three omega-3 pieces become one number.
    Summing is correct HERE because they are parts of a total in the same unit;
    it would be wrong for kcal + kJ, which are the same amount in different units.
    """
    totals = long_df.groupby(["fdc_id", "description", "nutrient"], as_index=False)["amount"].sum()
    wide = totals.pivot(index=["fdc_id", "description"], columns="nutrient", values="amount")
    wide = wide.reset_index()
    wide.columns.name = None

    # Make sure every nutrient column exists, even if no food reported it
    for col in sorted(set(NUTRIENTS.values())):
        if col not in wide.columns:
            wide[col] = float("nan")
    return wide


def add_food_info(wide: pd.DataFrame, food_list: pd.DataFrame) -> pd.DataFrame:
    """Merge our hand-made food list (names + food groups) onto the nutrient table.

    validate="one_to_one" makes pandas raise an error if any fdc_id appears twice,
    instead of silently duplicating rows.
    """
    merged = food_list.merge(wide, on="fdc_id", how="left", validate="one_to_one")
    no_data = merged[merged["description"].isna()]
    if not no_data.empty:
        raise ValueError(f"No nutrient data for: {no_data['food'].tolist()}")
    merged["food"] = merged["food"].str.strip().str.title()  # "kale raw" -> "Kale Raw"
    return merged


def add_density(df: pd.DataFrame) -> pd.DataFrame:
    """Add nutrient density columns: amount per 100 kcal and % Daily Value per 100 kcal.

    Comparing per 100 kcal (not per 100 g) removes the effect of water content,
    so dry oats and cooked quinoa can be compared fairly.
    density_score = average % DV per 100 kcal across nutrients, each capped at 100
    so one very high nutrient cannot dominate the score.
    """
    df = df.copy()
    calories = df["calories_kcal"].where(df["calories_kcal"] > 0)  # 0 kcal -> NaN, avoids dividing by zero

    pct_cols = []
    for nutrient, daily_value in DAILY_VALUES.items():
        per_100kcal = df[nutrient] / calories * 100
        df[f"{nutrient}_per_100kcal"] = per_100kcal.round(3)
        df[f"{nutrient}_pct_dv"] = (per_100kcal / daily_value * 100).round(1)
        pct_cols.append(f"{nutrient}_pct_dv")

    # mean() skips NaN, so a food missing a nutrient is scored on the ones it has
    df["density_score"] = df[pct_cols].clip(upper=100).mean(axis=1).round(1)
    df["nutrients_reported"] = df[list(DAILY_VALUES)].notna().sum(axis=1)
    return df.sort_values("density_score", ascending=False).reset_index(drop=True)


def build_density_table(foods: list[dict], food_list: pd.DataFrame) -> pd.DataFrame:
    """Run every transform step in order."""
    long_df = select_nutrients(flatten_nutrients(foods))
    wide = to_wide(long_df)
    merged = add_food_info(wide, food_list)
    return add_density(merged)
