# Whole-Food Nutrient Density Pipeline

**Which whole foods give the most nutrition per calorie?** This project is for people
building a whole-food diet who want to know which foods do the most nutritional work
for the calories they cost. A Python pipeline pulls nutrient data for 15 hand-picked
whole foods from the USDA FoodData Central API. It reshapes the nested JSON into one row
per food and converts 10 key nutrients (protein, fiber, iron, calcium, magnesium,
potassium, vitamin C, folate, vitamin A, omega-3) into **amount per 100 kcal** and
**% Daily Value per 100 kcal**. It then combines them into a single density score. Comparing
per calorie instead of per gram removes the effect of water content, so dry oats and
raw spinach can be compared fairly. A Streamlit dashboard ranks the foods and shows
each food's nutrient profile. Leafy greens (spinach, kale) come out on top.
Calorie-dense foods like almonds and oats rank low per calorie, even though they are nutritious per gram.

## How it works

```
data/foods.csv ──┐
(food, fdc_id,   │
 food_group)     ▼
          code/acquire.py ──► cache/usda_foods_raw.json   (raw API data, cached)
                 │
                 ▼
          code/transform.py   json_normalize → select nutrients → groupby + pivot
                 │            → merge food groups → per-100-kcal density + score
                 ▼
          cache/nutrient_density.csv   (one row per food: the pipeline output)
                 │
                 ▼
          code/dashboard.py   Streamlit + Plotly dashboard
```

`code/pipeline.py` runs acquire → transform → save in one command.

## Install

You need Python 3.10 or newer and git. Pick **one** of these two options.

**Option A: local virtual environment (macOS / Linux)**

```bash
git clone https://github.com/naomibarr/project.git nutrient-density-pipeline
cd nutrient-density-pipeline
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows, activate with `.venv\Scripts\activate` instead of `source .venv/bin/activate`.

**Option B: IST356 dev container / GitHub Codespace**

Open the repo in a Codespace, or in VS Code choose **Reopen in Container**. The
course image has the libraries; `requirements.txt` adds anything missing.

### API key (optional)

**The pipeline runs without a key.** The raw API data is committed in
`cache/usda_foods_raw.json`, and the pipeline uses that cache. You only need a key to
download fresh data or to add foods:

1. Get a free key at https://fdc.nal.usda.gov/api-key-signup
2. `cp .env.example .env` and paste the key after `USDA_API_KEY=`

`.env` is in `.gitignore`, so the key is never committed.

## Run

All commands run from the repository root.

```bash
python code/pipeline.py            # build cache/nutrient_density.csv (uses the cache)
python code/pipeline.py --refresh  # re-download from the USDA API (needs a key)
streamlit run code/dashboard.py    # open the dashboard at http://localhost:8501
pytest tests                       # run the 23 tests
```

To change the foods, edit `data/foods.csv`. Each row needs a `food` name, a USDA
`fdc_id` and a `food_group`. `python experiments/03_find_fdc_ids.py` lists candidate
IDs for each food name (needs a key).

## Project structure

| Path | What it is |
| --- | --- |
| `code/acquire.py` | API calls (batched, with timeout and error handling) and caching |
| `code/transform.py` | Reshaping, merging, density math |
| `code/pipeline.py` | Runs the pipeline end to end and checks the input file |
| `code/dashboard.py` | Streamlit dashboard |
| `data/foods.csv` | Hand-made list of foods, USDA IDs and food groups |
| `cache/` | Raw API data and the pipeline output |
| `tests/` | Unit tests, a fake-API acquire test, a smoke test, and dashboard tests (Streamlit AppTest) |
| `experiments/` | Early attempts kept for the development history |
| `notes/ai_log.md` | Notes on where AI output was wrong and how it was fixed |

## Development history

The commit history shows how the project got here:

1. **Experiment 1:** a first API call for one food, to see the JSON shape.
2. **Experiment 2 (fails):** fetching all foods and pivoting crashed with "Index contains
   duplicate entries", because "Energy" is listed twice (kcal and kJ).
3. **Experiment 2 fix:** labeling nutrients with their unit made the pivot work, but
   showed that the first search result was the wrong food 4 times out of 15
   (e.g. almonds → almond flour) and that calories were missing for some foods.
4. **Experiment 3:** pinning each food to an exact USDA `fdc_id`, all from one dataset (SR Legacy).
5. **Production pipeline:** modules in `code/`, batch API calls, caching, error
   handling, matching nutrients by number instead of name, and tests.
6. **Dashboard:** Streamlit + Plotly, with tests.

## Data sources

- **USDA FoodData Central API** (https://fdc.nal.usda.gov/), `/v1/foods` endpoint,
  **SR Legacy** dataset. Values are per 100 g of the edible portion. FoodData Central
  data is public domain (CC0).
- **FDA Daily Values** for adults (21 CFR 101.9), used to turn amounts into % Daily Value.
  Omega-3 has no official Daily Value, so the 1.6 g/day Adequate Intake for ALA
  (National Academies) is used as a reference.
- **`data/foods.csv`**: the food list and food groups, chosen by hand.

## Known limitations

- **Small, hand-picked list** (15 foods). The rankings compare these foods only.
- **Missing values:** USDA does not report every nutrient for every food (chia seeds
  have no vitamin A or folate). The score averages only the nutrients a food reports,
  which can favor foods with fewer reported values.
- **Omega-3 is approximate:** it adds total 18:3 fatty acids (mostly ALA), EPA and DHA.
  The score treats plant ALA and fish EPA/DHA as equal, which they are not nutritionally.
- **Per-calorie scoring favors very low-calorie foods.** Leafy greens win partly because
  they have so few calories. You would need a lot of spinach to get meaningful calories.
- **Raw vs. cooked** forms are mixed (raw spinach, cooked lentils, dry oats), which
  changes the nutrients.

## AI use statement

<!-- TODO (Naomi): rewrite this section in your own words before submitting. Keep the specifics. -->

I used **Claude Code** (Anthropic's Claude Opus 5.5, in the Claude desktop app) as a coding
assistant throughout this project, as the IST356 AI policy allows. I used it to:

- **Plan the project:** brainstorm topics and match pipeline steps to course units.
- **Write code:** it drafted the experiment scripts, the modules in `code/`, the
  dashboard and the tests, explaining each part, while I chose the direction and checked the results.
- **Set up tooling:** the virtual environment, git commits and pushes, and this README draft.

**My decisions:** the topic (holistic health), the audience, which foods to include,
the exact USDA item for each food (for example wild vs. farmed salmon), which nutrients matter,
and committing the failed experiment so the history shows it.

**Where the AI was wrong and how it was fixed** (details in `notes/ai_log.md`):

- Its first pivot crashed on duplicate "Energy" rows (kcal and kJ). Running the code
  exposed this, and the fix was to label nutrients by unit and later match them by number.
- Its "take the first search result" approach picked the wrong food 4 out of 15
  times (e.g. almond flour instead of almonds). I chose the correct USDA IDs by hand.
- It wrote a unit test that expected the wrong food to score highest. The test failed;
  working the numbers by hand showed the test, not the code, was wrong.

Commits made with AI help are marked `Co-Authored-By: Claude`.
