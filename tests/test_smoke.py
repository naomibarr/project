"""Smoke test: does the whole pipeline run start to finish without crashing?

It uses the committed cache (cache/usda_foods_raw.json), so it needs no API key
and no internet.
"""

import os
import subprocess
import sys

import pandas as pd
import pytest


@pytest.mark.skipif(not os.path.exists("cache/usda_foods_raw.json"), reason="no cached API data")
def test_pipeline_runs(tmp_path):
    result = subprocess.run(
        [sys.executable, "code/pipeline.py"], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stderr
    assert "Using cached data" in result.stdout

    output = pd.read_csv("cache/nutrient_density.csv")
    foods = pd.read_csv("data/foods.csv")
    assert len(output) == len(foods)
    assert output["density_score"].notna().all()
