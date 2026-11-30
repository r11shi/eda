"""Makes the notebooks easy to read: short notes instead of long text, and tidy code (black).

    python build_docs/clean_notebooks.py        (needs: pip install black)
Then re-run the notebooks so the outputs match the code (scripts/part.sh A / G / H / I, or Run_All_Parts.cmd).
"""
import json
from pathlib import Path

import black

NB = Path(__file__).resolve().parents[1] / "notebooks"
TEAM = "**Team:** Aryan Tandale · Omkar Patil · Vishwaraj Savairam · Rushikesh Maddewad · Exploratory Data Analytics (PEC)"

NEW = {  # notebook -> {cell index: new markdown}
    "01_data_curation.ipynb": {
        0: f"""# Part A: Understanding and cleaning the data
{TEAM}

**Goal:** turn the city's raw file into clean data we can trust.

| Item | Value |
|---|---|
| Dataset | Food Inspections, City of Chicago open data portal (`4ijn-s7e5`) |
| Period | 1 January 2022 to 31 December 2025 |
| Size | 73,630 rows, 17 columns |""",
        11: """**Output:**
- 29 duplicate reports removed; wrong risk code "All" → Unknown (rows kept).
- 217 facility-type spellings → 7 groups; violation count counted from the text.
- 11,864 visits were not real inspections (Out of Business, No Entry …): kept but marked *not completed*.

**Why:** every rule fixes a problem we saw in the profiling, so nothing is changed without a reason.""",
    },
    "02_eda.ipynb": {
        0: f"""# Part A: Exploratory data analysis (EDA)
{TEAM}

**Goal:** understand the 61,737 completed inspections with tables and charts.""",
        8: """**Output:** violations per inspection: average 3.77, median 3, max 40, right-skewed (most 0-5).
Fails average 6.94 violations, passes 2.25. High counts are real, so they are kept.

**Why:** this is the number the regression predicts later.""",
        14: """**Output:** of completed inspections 61.1% pass, 15.8% conditional, 23.1% fail.
80% are high-risk places and 71% are restaurants. Complaint inspections have the largest share of fails.

**Why:** shows which groups are big and which groups fail more.""",
        18: """**Output:** inspections grow from 14,281 (2022) to 16,052 (2025); the fail rate falls from 24.9% to 21.1%.
No stable busy season; weekends are almost empty.

**Why:** the brief asks for yearly, monthly and weekday trends.""",
        24: """**Output:** 99.6% of inspections have a valid location inside Chicago.
The busiest ZIP codes are not the ones with the highest fail rate.

**Why:** volume and rate tell different stories; both are needed to plan inspections.""",
        28: """**Output:** restaurants have the most fails (volume) but an average fail rate (22.9%);
grocery/retail fails more often (24.9%). Complaint inspections fail most (37.6%).

**Why:** count shows the workload, rate shows the risk.""",
    },
    "07_regression.ipynb": {
        0: f"""# Part G: Regression – predict the number of violations
{TEAM}

**Goal:** predict how many violations an inspection will find, using only what is known before the visit.""",
        3: """## 1. Target and inputs
- **Target:** `violation_count` (61,185 inspections with a known count).
- **Inputs:** facility type, risk, inspection type, month, weekday, ZIP, previous result, previous violation count.
- **Not used:** the result of the same inspection (known only after the visit = data leakage).""",
        6: """## 2. Turning words into numbers
- **One-hot encoding:** each word column becomes 0/1 columns.
- Rare values (fewer than 100 rows) are grouped together, which keeps the model stable.""",
        11: """**Output (tested on 2025):**

| Model | MAE | R² |
|---|---|---|
| Baseline: always the average | 2.71 | 0.00 |
| Simple: previous violations | 2.50 | 0.05 |
| Multiple: all inputs | **2.45** | **0.12** |

**Meaning:** the model is about 2.45 violations off on average, better than guessing (2.71) but weak (R² 0.12).""",
        16: """**Output:** some ZIP codes add about +4.5 violations; re-inspections have about −2.4;
complaint inspections +1.2; low-risk places −1.3.

**Why:** shows which inputs push the prediction up or down.""",
        22: """**Output:**
- **VIF:** only 5 of 102 inputs overlap noticeably (e.g. Restaurant).
- **Breusch-Pagan:** the error grows with the prediction (normal for count data).
- **Outliers:** 1.9% of inspections cause about 25% of the squared error.""",
        23: """## Conclusion
- Violations are hard to predict before the visit: MAE 2.45 vs 2.71 for guessing, R² 0.12.
- Location, inspection type and the previous count help most.
- Use it to rank places to visit, not to decide results.""",
    },
    "08_association_mining.ipynb": {
        0: f"""# Part H: Association rules – Apriori and FP-Growth
{TEAM}

**Goal:** find characteristics that often happen together in an inspection (IF A THEN B).""",
        3: """## 1. Making the baskets
Each inspection becomes one basket of 7 items: facility type, risk, inspection type, result,
violation band (None, Low 1-2, Medium 3-5, High 6-9, Very High 10+), area and season.""",
        8: """**Output:** 61,185 baskets, 35 items. Most common: Risk=High (82%), Restaurant (69%), Pass (62%).

**Why:** support of single items is the starting point of Apriori.""",
        9: """## 2. Apriori
- **Minimum support 2%:** a set must appear in at least ~1,200 inspections.
- **Minimum confidence 30%:** a fail is normally 23%, so 30%+ already means something.""",
        15: """**Output:** FP-Growth finds exactly the same 1,198 item sets as Apriori.

**Why both:** Apriori grows sets level by level; FP-Growth uses a compact tree and needs no candidates.
Same result = the rules do not depend on the method.""",
        16: """## 4. Choosing useful rules
- **Support:** how often A and B happen together. **Confidence:** how often B happens when A happens.
- **Lift:** confidence ÷ normal rate of B (above 1 = linked).
- Keep: support ≥ 2%, confidence ≥ 30%, lift ≥ 1.3; drop obvious and repeated rules.""",
        24: """**Output:** 275 rules → 41 after removing obvious/repeated ones → 14 shown.
- **10+ violations ⇒ Fail:** 69% confidence, lift 3.0.
- **6-9 violations ⇒ Fail:** 43%. **Schools ⇒ routine inspections:** 73%.

**Use:** 10+ violations can trigger an early re-inspection.""",
        25: """## Conclusion
- Apriori and FP-Growth: same 1,198 frequent item sets.
- 14 useful rules; the strongest links many violations with failing.""",
    },
    "09_decision_tree.ipynb": {
        0: f"""# Part I: Decision tree – will an inspection fail?
{TEAM}

**Goal:** predict fail (1) or not (0) with a tree of yes/no questions (CART, Gini index).""",
        3: """## 1. Inputs and split
- **Inputs (known before the visit):** facility type, risk, inspection type, month, weekday, area, ZIP, previous result, previous violations, days since the last visit.
- **Split by time:** train 2022-23, tune on 2024, test once on 2025.""",
        6: """## 2. Plan
Word columns are one-hot encoded. Settings are chosen on 2024 using **ROC-AUC**,
because only ~23% fail and accuracy alone would favour always saying "pass".""",
        11: """**Output:** deeper trees score higher on training data but lower on 2024 (**overfitting**).
Bigger leaves (min_samples_leaf) make the tree more stable.""",
        14: """**Output:** best of 420 settings: **depth 8, at least 200 inspections per leaf**, 2024 AUC 0.636.""",
        22: """**Output (2025):**
- AUC **0.635** (random = 0.5). Always "pass" is 78.9% accurate but catches no fails.
- Cut-off 0.5 catches only 4% of fails; cut-off **0.217** catches **61%** (precision 29%).
- Most important: previous result = Fail, complaint inspection, previous violations.""",
        28: """**Output:**
- **Riskiest path:** not a previous fail + complaint + more than 6 previous violations + 147+ days → ~58% fail.
- **Safest path:** a quick re-check after a fail → about 4-5% fail.

**Why:** a tree is easy to explain as yes/no questions.""",
        32: """## Conclusion
- Gini tree, depth 8, tuned on 2024: AUC 0.635 on 2025, catches 61% of fails at cut-off 0.217.
- Best clue: whether the previous inspection failed.
- Use it to rank inspections by risk, together with inspector judgement.""",
    },
}

mode = black.Mode(line_length=100)
for name, cells in NEW.items():
    path = NB / name
    nb = json.loads(path.read_text(encoding="utf-8"))
    for i, text in cells.items():
        assert nb["cells"][i]["cell_type"] == "markdown", (name, i)
        nb["cells"][i]["source"] = text.splitlines(keepends=True)
    for c in nb["cells"]:
        if c["cell_type"] != "code":
            continue
        src = "".join(c["source"])
        try:
            new = black.format_str(src, mode=mode).rstrip("\n")
        except Exception as e:   # leave a cell black cannot parse as it is
            print("  kept as is:", name, str(e)[:80])
            continue
        c["source"] = new.splitlines(keepends=True)
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("cleaned", name)
