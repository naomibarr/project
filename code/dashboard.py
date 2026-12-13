"""Step 4: a Streamlit dashboard built on the pipeline output.

    streamlit run code/dashboard.py

Reads cache/nutrient_density.csv (made by code/pipeline.py) and answers:
"Which whole foods give the most nutrition per calorie?"
Course concepts: Streamlit widgets and st.cache_data (2-2), Plotly Express (6-3).
"""

import pandas as pd
import plotly.express as px
import streamlit as st

DATA_FILE = "cache/nutrient_density.csv"

# Nutrient column prefix -> label shown in the dashboard
NUTRIENT_LABELS = {
    "protein_g": "Protein (g)",
    "fiber_g": "Fiber (g)",
    "iron_mg": "Iron (mg)",
    "calcium_mg": "Calcium (mg)",
    "magnesium_mg": "Magnesium (mg)",
    "potassium_mg": "Potassium (mg)",
    "vitamin_c_mg": "Vitamin C (mg)",
    "folate_ug": "Folate (µg)",
    "vitamin_a_ug": "Vitamin A (µg)",
    "omega3_g": "Omega-3 (g)",
}

# Each food group always keeps the same color, even when filters hide other groups
GROUP_COLORS = {
    "Vegetables": "#257de0",
    "Legumes": "#f47230",
    "Nuts & Seeds": "#00b894",
    "Whole Grains": "#f2a600",
    "Fruits": "#ee7fac",
    "Animal Protein": "#6a4ce2",
}

SCORE = "Overall density score"


@st.cache_data
def load_data(path: str = DATA_FILE) -> pd.DataFrame:
    """Read the pipeline output once; Streamlit reuses it on every rerun."""
    return pd.read_csv(path)


def style(fig, height):
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=10, r=10, t=10, b=10),
        legend_title_text="Food group",
        font=dict(color="#191919"),
        barcornerradius=4,
    )
    fig.update_xaxes(gridcolor="#e7e7e7", zeroline=True, zerolinecolor="#c2c2c2")
    fig.update_yaxes(gridcolor="#e7e7e7")
    return fig


st.set_page_config(page_title="Whole-Food Nutrient Density", layout="wide")
st.title("Which whole foods give the most nutrition per calorie?")
st.caption(
    "For people building a whole-food diet. Data: USDA FoodData Central (SR Legacy), "
    "15 foods chosen by hand. Scores compare nutrients per 100 kcal against adult Daily Values."
)

try:
    df = load_data()
except FileNotFoundError:
    st.error("No data yet. Run `python code/pipeline.py` first, then reload this page.")
    st.stop()

# ---- Filters (one row, above the charts) ----
col1, col2, col3 = st.columns([2, 2, 1])
groups = col1.multiselect("Food groups", sorted(df["food_group"].unique()), default=sorted(df["food_group"].unique()))
measure = col2.selectbox("Rank foods by", [SCORE] + list(NUTRIENT_LABELS.values()))
basis = col3.radio("Amount per", ["100 kcal", "100 g"], disabled=(measure == SCORE),
                   help="Per 100 g favors dry, calorie-dense foods. Per 100 kcal compares fairly.")

view = df[df["food_group"].isin(groups)]
if view.empty:
    st.warning("Pick at least one food group.")
    st.stop()

# Work out which column to plot
if measure == SCORE:
    value_col, axis_label = "density_score", "Density score (avg % Daily Value per 100 kcal, each capped at 100)"
else:
    nutrient = next(k for k, v in NUTRIENT_LABELS.items() if v == measure)
    value_col = f"{nutrient}_per_100kcal" if basis == "100 kcal" else nutrient
    axis_label = f"{measure} per {basis}"

ranked = view.dropna(subset=[value_col]).sort_values(value_col, ascending=True)
not_reported = view.loc[view[value_col].isna(), "food"].tolist()

# ---- Headline numbers ----
top = ranked.iloc[-1]
group_avg = view.groupby("food_group")["density_score"].mean().sort_values(ascending=False)
m1, m2, m3 = st.columns(3)
m1.metric(f"Top food by {measure.lower()}", top["food"], f"{top[value_col]:,.1f}", delta_color="off", delta_arrow="off")
m2.metric("Highest-scoring food group", group_avg.index[0], f"avg score {group_avg.iloc[0]:.1f}", delta_color="off", delta_arrow="off")
m3.metric("Foods shown", len(view))

# ---- Chart 1: ranking ----
st.subheader(f"Foods ranked by {measure.lower()}" + ("" if measure == SCORE else f" per {basis}"))
fig = px.bar(
    ranked, x=value_col, y="food", color="food_group", orientation="h",
    color_discrete_map=GROUP_COLORS, category_orders={"food_group": list(GROUP_COLORS)},
    labels={value_col: axis_label, "food": "", "food_group": "Food group"},
    hover_data={"calories_kcal": ":.0f", "description": True, value_col: ":.2f"},
)
fig.update_yaxes(categoryorder="array", categoryarray=ranked["food"].tolist())
st.plotly_chart(style(fig, 40 * len(ranked) + 80), width="stretch")
if not_reported:
    st.caption(f"Not reported by USDA for: {', '.join(not_reported)} (left off the chart, not counted as zero).")

# ---- Chart 2: nutrient profile heatmap ----
st.subheader("Nutrient profile: % Daily Value per 100 kcal")
st.caption("Darker = more of that nutrient per calorie. Capped at 100% so one huge value doesn't wash out the rest. Blank = not reported.")
pct_cols = [f"{k}_pct_dv" for k in NUTRIENT_LABELS]
heat = view.set_index("food")[pct_cols].clip(upper=100)
heat.columns = list(NUTRIENT_LABELS.values())
heat = heat.loc[view.sort_values("density_score", ascending=False)["food"]]
fig2 = px.imshow(
    heat, color_continuous_scale=["#f4f9fe", "#84b9f3", "#257de0", "#0e3d7e"],
    zmin=0, zmax=100, aspect="auto", labels=dict(color="% DV", x="", y=""),
)
fig2.update_traces(hovertemplate="%{y}<br>%{x}: %{z:.0f}% DV per 100 kcal<extra></extra>", xgap=2, ygap=2)
st.plotly_chart(style(fig2, 34 * len(heat) + 120), width="stretch")

# ---- Table view ----
with st.expander("See the data table"):
    cols = ["food", "food_group", "calories_kcal", "density_score", "nutrients_reported"] + list(NUTRIENT_LABELS)
    st.dataframe(view[cols].rename(columns=NUTRIENT_LABELS), hide_index=True, width="stretch")
    st.caption("Nutrient amounts here are per 100 g, as published by USDA.")
