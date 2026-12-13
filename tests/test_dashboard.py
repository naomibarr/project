"""Dashboard tests using Streamlit's built-in AppTest (no browser needed).

They run the app on the pipeline output and change the widgets like a user would.
"""

import os

import pytest
from streamlit.testing.v1 import AppTest

pytestmark = pytest.mark.skipif(
    not os.path.exists("cache/nutrient_density.csv"), reason="run code/pipeline.py first"
)


def start_app():
    at = AppTest.from_file(os.path.abspath("code/dashboard.py"), default_timeout=30)
    at.run()
    assert not at.exception, at.exception
    return at


def test_dashboard_loads_with_top_food():
    at = start_app()
    assert at.metric[0].value == "Spinach Raw"
    assert at.metric[2].value == "15"


def test_rank_by_one_nutrient_per_100g():
    at = start_app()
    at.selectbox[0].select("Protein (g)").run()
    at.radio[0].set_value("100 g").run()
    assert not at.exception
    # Per 100 g, almonds have the most protein (21.2 g)
    assert at.metric[0].value == "Almonds"


def test_filter_to_one_group():
    at = start_app()
    at.multiselect[0].set_value(["Legumes"]).run()
    assert not at.exception
    assert at.metric[2].value == "3"
    assert at.metric[1].value == "Legumes"


def test_no_groups_selected_shows_warning():
    at = start_app()
    at.multiselect[0].set_value([]).run()
    assert at.warning[0].value == "Pick at least one food group."
