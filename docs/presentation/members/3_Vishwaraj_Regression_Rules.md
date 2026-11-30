# Vishwaraj: regression and association rules

**Vishwaraj Savairam (202502040035)** · Parts G, H · You explain two models built on the warehouse.

## The whole project in 5 lines

1. **Aryan:** we cleaned the Chicago inspection data and explored it with charts.
2. **Omkar:** we stored it in a data warehouse (star schema) and asked questions with OLAP.
3. **Vishwaraj:** regression predicts violations; association rules find things that happen together.
4. **Rushikesh:** decision tree predicts fails; Citus spreads the data over 3 servers; Kafka → Spark → ClickHouse → Grafana shows it live.
5. **Result:** 23% of inspections fail, falling from 25% to 21%; complaint inspections fail most.

## Your part in short

- **Input:** one table from the warehouse where each inspection also knows the **previous inspection** of the same place.
- **Regression:** predicts the **number of violations**. Error **2.45** vs **2.71** for guessing; **R² 0.12**.
- **Association rules:** **Apriori** and **FP-Growth** found the same **1,198** frequent item sets. Best rule: **10+ violations ⇒ Fail** (69%, 3× normal).

## Words to know

| Word | Meaning |
|---|---|
| Target | What we predict: number of violations |
| Train / test | Learn on 2022-24, check on 2025 |
| One-hot encoding | A word column → 0/1 columns |
| MAE | Average size of the mistake (lower is better) |
| R² | Share of the differences the model explains (0 to 1) |
| Support | How often items appear together |
| Confidence | If A happens, how often B also happens |
| Lift | Confidence ÷ normal rate of B (above 1 = linked) |

## Regression: how we did it

![Regression step by step](../../images/diagrams/flow_regression.svg)

1. Keep 61,185 inspections with a known violation count.
2. **Inputs:** facility type, risk, inspection type, month, ZIP, previous result, previous violations, days since last visit.
3. **Split by time:** train 2022-24 (45,266), test 2025 (15,919). Never the future while learning.
4. **One-hot encode** word columns → 102 input columns.
5. Fit **baseline** (always the average), **simple** (previous violations only), **multiple** (all inputs).

**How the data is spread:** violations go from 0 to 40, average 3.8, middle value 3. Most have 0-5, a few are very high (**right-skewed**). Fails average 6.9 violations, passes 2.3. 80% of places are high risk, 70% are restaurants.

## Regression: what came out

| Model (tested on 2025) | MAE | R² |
|---|---|---|
| Baseline (average) | 2.71 | 0.00 |
| Simple: previous violations | 2.50 | 0.05 |
| **Multiple: all inputs** | **2.45** | **0.12** |

- Simple formula: **violations = 2.74 + 0.21 × previous violations**.
- Biggest effects: some **ZIP codes +4.5**, **re-inspections −2.4**, complaints +1.2, low risk −1.3.
- **"Accuracy":** for numbers we use error, not accuracy: we are **2.45 violations** off on average. R² 0.12 = explains 12%. Better than guessing, but weak.

## Association rules: how we did it

![Association rules step by step](../../images/diagrams/flow_rules.svg)

1. Each inspection = a **basket of 7 items**, e.g. `Risk=High`, `InspType=Complaint`, `Violations=10+`, `Result=Fail`.
2. Find item sets in at least **2%** of baskets (support), using **Apriori** and **FP-Growth**.
3. Make rules **A ⇒ B** with confidence ≥ 30%; keep lift ≥ 1.3; drop obvious rules. 275 → **14 rules**.

| | Apriori | FP-Growth |
|---|---|---|
| How | Level by level: singles → pairs → triples; skips sets with a rare part | Builds one compact tree, reads sets from it, no candidates |
| Why | Classic method, easy to explain | Usually faster on big data |
| Output | 1,198 item sets | the **same** 1,198 |

## Association rules: what came out

![One rule explained](../../images/diagrams/assoc_rule.svg)

> **10+ violations ⇒ Fail:** support 5.4% (both happen), confidence 69% (of 10+ inspections, 69% fail), lift 3.0 (3× the normal 23%).

Other rules: 6-9 violations ⇒ Fail (43%) · schools ⇒ routine inspections (73%) · low risk ⇒ grocery store (62%, lift 6.5).

## Why this method and not another

| We chose | Instead of | Why |
|---|---|---|
| Linear regression | a complex model | asked in the brief; each coefficient is easy to explain |
| Split by time | random split | the model must never learn from the future |
| MAE and R² | accuracy | the target is a number, not yes/no |
| Apriori + FP-Growth | only one | Apriori is the classic; FP-Growth checks it, faster on big data |

## Notebook output screenshots

![Notebook 07: the scores](../../images/notebook_shots/v3_regression_scores.png)

> One row per model: the multiple model has the lowest MAE (2.45) and highest R² (0.12).

![Notebook 07: simple regression](../../images/notebook_shots/v2_simple_regression.png)

> violations = 2.737 + 0.209 × previous violations, and the fitted line.

![Notebook 08: Apriori](../../images/notebook_shots/v4_apriori.png)

> 1,198 frequent item sets by size, 3,951 rules.

![Notebook 08: FP-Growth vs Apriori](../../images/notebook_shots/v5_fpgrowth_compare.png)

> "identical to Apriori: True", and the time of both methods.

## How it helps

- Regression gives an expected number of violations, so inspectors can **rank** places to visit.
- Rules give simple triggers, e.g. **10+ violations → re-inspect early**.

## Questions and answers

1. **What does regression predict?** The number of violations in an inspection.
2. **Which inputs?** Facility type, risk, inspection type, month, ZIP, previous result and violations.
3. **Why not use the current result?** It is known only after the visit (data leakage).
4. **Why split by time?** We predict the future from the past, like in real life.
5. **What is one-hot encoding?** Turning words into 0/1 columns.
6. **Why a baseline?** A model is useful only if it beats always guessing the average.
7. **Model accuracy?** MAE 2.45 violations (baseline 2.71), R² 0.12.
8. **What does R² 0.12 mean?** The model explains 12% of the differences.
9. **Is the model good?** Better than guessing, but weak: good for ranking, not deciding.
10. **What matters most?** ZIP code and whether it is a re-inspection.
11. **How are violations distributed?** 0-40, average 3.8, most 0-5, right-skewed.
12. **What is an association rule?** "IF A THEN B".
13. **What is a basket here?** One inspection with 7 items.
14. **Support, confidence, lift?** How often together; how often B given A; how much more than normal.
15. **Where is Apriori used?** To find the frequent item sets before making rules.
16. **How does Apriori work?** Grows sets level by level and skips sets with a rare part.
17. **How is FP-Growth different?** Uses a tree, no candidate sets, usually faster.
18. **Same results?** Yes, both found 1,198 item sets.
19. **Best rule?** 10+ violations ⇒ Fail, 69%, lift 3.0.
20. **How does it help?** Early re-inspection when an inspection has 10+ violations.

## Viva script (about 1 minute)

> I am Vishwaraj. My part is **regression** and **association rules**.
>
> From the warehouse we made one table where each inspection also knows the **previous inspection**.
>
> **Regression** predicts the **number of violations**. We trained on 2022-24 and tested on 2025. Our error is **2.45 violations**, compared with **2.71** for guessing, and **R² is 0.12**: better than guessing but weak. The **ZIP code** and **re-inspections** matter most.
>
> **Association rules** find things that happen together. Each inspection is a basket of 7 items. **Apriori** works level by level, **FP-Growth** uses a tree; both found the **same 1,198 sets**. Best rule: **10+ violations ⇒ Fail**, 69% of the time, **3 times** the normal rate.
>
> Rushikesh will now explain the decision tree, distributed and real-time parts.
