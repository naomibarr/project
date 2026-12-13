"""Unit tests for transform.py, using tiny hand-made data we can check by hand."""

import math

import pandas as pd
import pytest

from transform import add_density, add_food_info, build_density_table, flatten_nutrients, select_nutrients, to_wide


def nutrient(number, amount):
    return {"number": number, "name": "x", "amount": amount, "unitName": "x"}


# Two fake foods shaped like the USDA /foods (abridged) response
FAKE_FOODS = [
    {
        "fdcId": 1,
        "description": "Fake fish",
        "foodNutrients": [
            nutrient("208", 200),  # calories (KCAL)
            nutrient("268", 837),  # energy in kJ -> must be IGNORED, not mixed with kcal
            nutrient("203", 20),   # protein
            nutrient("619", 0.5),  # omega-3 pieces: 0.5 + 0.3 + 1.2 = 2.0
            nutrient("629", 0.3),
            nutrient("621", 1.2),
        ],
    },
    {
        "fdcId": 2,
        "description": "Fake leaf",
        "foodNutrients": [
            nutrient("208", 25),
            nutrient("203", 2.5),
            nutrient("291", 2.8),  # fiber
        ],
    },
]

FOOD_LIST = pd.DataFrame(
    {"food": ["fake fish", "fake leaf"], "fdc_id": [1, 2], "food_group": ["Animal Protein", "Vegetables"]}
)


def test_flatten_makes_one_row_per_nutrient():
    long_df = flatten_nutrients(FAKE_FOODS)
    assert len(long_df) == 9
    assert list(long_df.columns) == ["fdc_id", "description", "number", "amount"]


def test_select_ignores_kilojoules():
    long_df = select_nutrients(flatten_nutrients(FAKE_FOODS))
    assert "268" not in long_df["number"].values


def test_to_wide_sums_omega3_pieces():
    wide = to_wide(select_nutrients(flatten_nutrients(FAKE_FOODS)))
    fish = wide[wide["fdc_id"] == 1].iloc[0]
    assert fish["omega3_g"] == pytest.approx(2.0)
    assert fish["calories_kcal"] == 200  # kcal only, not kcal + kJ


def test_to_wide_has_one_row_per_food_and_nan_for_missing():
    wide = to_wide(select_nutrients(flatten_nutrients(FAKE_FOODS)))
    assert len(wide) == 2
    leaf = wide[wide["fdc_id"] == 2].iloc[0]
    assert math.isnan(leaf["omega3_g"])  # not reported -> NaN, not 0
    assert math.isnan(leaf["vitamin_c_mg"])  # column exists even though no food reported it


def test_add_food_info_merges_groups_and_cleans_names():
    wide = to_wide(select_nutrients(flatten_nutrients(FAKE_FOODS)))
    merged = add_food_info(wide, FOOD_LIST)
    assert merged.loc[merged["fdc_id"] == 2, "food_group"].item() == "Vegetables"
    assert merged.loc[merged["fdc_id"] == 1, "food"].item() == "Fake Fish"


def test_add_food_info_errors_when_food_has_no_data():
    wide = to_wide(select_nutrients(flatten_nutrients(FAKE_FOODS)))
    extra = pd.concat(
        [FOOD_LIST, pd.DataFrame({"food": ["ghost"], "fdc_id": [99], "food_group": ["Fruits"]})]
    )
    with pytest.raises(ValueError, match="ghost"):
        add_food_info(wide, extra)


def test_density_per_100kcal_math():
    table = build_density_table(FAKE_FOODS, FOOD_LIST)
    leaf = table[table["fdc_id"] == 2].iloc[0]
    # 2.5 g protein in 25 kcal -> 10 g per 100 kcal -> 10 / 50 g DV = 20% DV
    assert leaf["protein_g_per_100kcal"] == pytest.approx(10.0)
    assert leaf["protein_g_pct_dv"] == pytest.approx(20.0)


def test_density_zero_calories_gives_nan_not_crash():
    df = pd.DataFrame({"calories_kcal": [0.0], "protein_g": [1.0]})
    for col in ["fiber_g", "iron_mg", "calcium_mg", "magnesium_mg", "potassium_mg",
                "vitamin_c_mg", "folate_ug", "vitamin_a_ug", "omega3_g"]:
        df[col] = float("nan")
    result = add_density(df)
    assert math.isnan(result.loc[0, "protein_g_per_100kcal"])


def test_density_score_averages_and_sorts():
    table = build_density_table(FAKE_FOODS, FOOD_LIST)
    # fake fish: protein 10 g/100 kcal = 20% DV, omega-3 1 g/100 kcal = 62.5% DV -> mean 41.25
    # fake leaf: protein 20% DV, fiber 11.2 g/100 kcal = 40% DV -> mean 30
    # (An earlier version of this test, written by AI, expected the leaf to win.
    #  Working the numbers by hand showed the test, not the code, was wrong.)
    assert table.iloc[0]["food"] == "Fake Fish"  # sorted highest score first
    assert table.iloc[0]["density_score"] == pytest.approx(41.2, abs=0.1)
    assert table.iloc[1]["density_score"] == pytest.approx(30.0)


def test_density_score_caps_each_nutrient_at_100():
    df = pd.DataFrame({"calories_kcal": [10.0], "vitamin_c_mg": [90.0], "protein_g": [0.0]})
    for col in ["fiber_g", "iron_mg", "calcium_mg", "magnesium_mg", "potassium_mg",
                "folate_ug", "vitamin_a_ug", "omega3_g"]:
        df[col] = float("nan")
    result = add_density(df)
    # vitamin C: 90 mg in 10 kcal -> 1000% DV per 100 kcal, capped to 100; protein 0%
    assert result.loc[0, "vitamin_c_mg_pct_dv"] == pytest.approx(1000.0)
    assert result.loc[0, "density_score"] == pytest.approx(50.0)
