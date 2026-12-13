# AI log

Running notes on where AI (Claude Code) output was wrong, incomplete, or needed
changing, and how it was caught. Raw material for the README AI statement and
the Video 2 "AI use" section. Add your own entries and reactions in your own words.

## 1. Experiment 2: pivot crashed on duplicate "Energy" rows
- **What AI wrote:** a pivot on `nutrientName` alone.
- **What went wrong:** `ValueError: Index contains duplicate entries, cannot reshape`.
  "Energy" appears twice per food (KCAL and kJ).
- **How it was found:** running the script; then filtering for duplicated
  nutrient names showed the two Energy rows.
- **Fix:** label each nutrient with its unit first (commit 3023402). Rejected
  `pivot_table`, because it would average kcal and kJ into a wrong number.
- **Later improvement:** the production code matches on nutrient *number*, not name.

## 2. Experiment 2: "take the first search result" picked wrong foods
- **What AI wrote:** `best = hits[0]`.
- **What went wrong:** 4 of 15 foods matched the wrong item (almond flour,
  puffed chickpeas, puffed oats, sweet potato leaves).
- **How it was found:** reading the printed matches.
- **Fix:** pinned each food to an exact `fdc_id`, chosen by a person from the
  candidates listed by experiments/03_find_fdc_ids.py (commit 03683a6).

## 3. Production tests: a test expected the wrong answer
- **What AI wrote:** `test_density_score_caps_each_nutrient_at_100` expected
  "Fake Leaf" to have the highest density score.
- **What went wrong:** the test failed. Working the numbers by hand
  (fish: (20 + 62.5) / 2 = 41.25; leaf: (20 + 40) / 2 = 30) showed the *code*
  was right and the *test* was wrong. The test also did not really check the
  100% cap it was named after.
- **Fix:** corrected the expected values, and wrote a separate test that really
  checks the cap.
- **Lesson / weakness it revealed:** the score averages only the nutrients a
  food reports, so a food with fewer reported nutrients can score higher
  (see gap analysis).
