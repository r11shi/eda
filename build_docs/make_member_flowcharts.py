"""Simple top-to-bottom flowcharts of each part's method, for the member guides (docs/images/diagrams/flow_*.svg).

    python build_docs/make_member_flowcharts.py
"""
from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "docs" / "images" / "diagrams"
COL = {  # fill, stroke  (CSS variables with fallbacks, like the other diagrams)
    "in": ("var(--d-box,#ffffff)", "var(--d-line,#c9c8c2)"),
    "step": ("var(--d-tint,#eaf0fd)", "var(--d-acc,#2f5bd3)"),
    "out": ("var(--d-tint2,#e6f4ec)", "var(--d-acc2,#1f8a5b)"),
    "bad": ("var(--d-tint3,#fbeae4)", "var(--d-warm,#c2542d)"),
}
W, BH, GAP, X0 = 560, 58, 26, 20


def box(x, y, w, title, sub, kind):
    fill, stroke = COL[kind]
    s = (f'<rect x="{x}" y="{y}" width="{w}" height="{BH}" rx="9" style="fill:{fill};stroke:{stroke};stroke-width:1.5"/>'
         f'<text x="{x + w / 2}" y="{y + (24 if sub else 34)}" text-anchor="middle" '
         f'style="fill:var(--d-ink,#21201c);font:600 15px Inter,Segoe UI,sans-serif">{escape(title)}</text>')
    if sub:
        s += (f'<text x="{x + w / 2}" y="{y + 43}" text-anchor="middle" '
              f'style="fill:var(--d-mute,#63635e);font:400 12.5px Inter,Segoe UI,sans-serif">{escape(sub)}</text>')
    return s


def arrow(x1, y1, x2, y2):
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2 - 2}" marker-end="url(#ah)" '
            f'style="stroke:var(--d-mute,#63635e);stroke-width:1.5"/>')


def flow(name, title, steps, branch=None):
    """steps: list of (title, sub, kind). branch: (index, [(title, sub, kind), (title, sub, kind)]) = the step splits in two."""
    parts, y = [], 16
    n = len(steps)
    for i, (t, s, k) in enumerate(steps):
        parts.append(box(X0, y, W, t, s, k))
        nxt = y + BH + GAP
        if branch and i == branch[0]:
            (lt, ls, lk), (rt, rs, rk) = branch[1]
            half = (W - 20) / 2
            parts += [arrow(X0 + W / 2, y + BH, X0 + half / 2, nxt), arrow(X0 + W / 2, y + BH, X0 + W - half / 2, nxt),
                      box(X0, nxt, half, lt, ls, lk), box(X0 + half + 20, nxt, half, rt, rs, rk)]
            y = nxt + BH + GAP
            if i < n - 1:
                parts += [arrow(X0 + half / 2, nxt + BH, X0 + W / 2, y), arrow(X0 + W - half / 2, nxt + BH, X0 + W / 2, y)]
            continue
        if i < n - 1:
            parts.append(arrow(X0 + W / 2, y + BH, X0 + W / 2, nxt))
        y = nxt
    h = y - GAP + 16
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W + 2 * X0} {h}" role="img" aria-label="{escape(title)}">'
           f'<title>{escape(title)}</title><defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
           f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" style="fill:var(--d-mute,#63635e)"/></marker></defs>'
           + "".join(parts) + "</svg>")
    (OUT / f"flow_{name}.svg").write_text(svg, encoding="utf-8")
    print("written", f"flow_{name}.svg")


flow("data", "Part A: from the raw file to clean data and charts", [
    ("Download the data", "City of Chicago Food Inspections, 2022-2025: 73,630 rows, 17 columns", "in"),
    ("Profile every column", "count missing values, list the real values, find problems", "step"),
    ("Clean with written rules", "29 duplicates removed · bad codes -> Unknown · 217 types -> 7 groups", "step"),
    ("Add new columns", "violation count, year, season, result group, risk group, area …", "step"),
    ("Keep the completed inspections", "73,601 clean rows -> 61,737 real inspections", "step"),
    ("Explore with charts (EDA)", "numbers · categories · time · places · results", "step"),
    ("Clean file + findings", "data/curated/inspections_curated.csv", "out"),
])
flow("warehouse", "Parts B, C, F: warehouse, loading and OLAP", [
    ("Clean file from Part A", "61,737 completed inspections", "in"),
    ("Design the star schema", "1 fact table (one inspection per row) + 5 dimension tables", "step"),
    ("Staging", "COPY the rows into a waiting table", "step"),
    ("Load procedure", "add new places, look up keys, insert fact rows", "step"),
    ("5 checks", "every check must be 0 (no missing keys, no duplicates …)", "step"),
    ("Initial load + incremental load", "60,608 rows (2022-Nov 2025) + 1,129 rows (Dec 2025)", "out"),
    ("OLAP queries", "roll-up · drill-down · slice · dice · pivot", "step"),
    ("Answers + dashboard", "10 business questions, 6-page dashboard", "out"),
])
flow("regression", "Part G: regression method", [
    ("Analytics table from the warehouse", "61,737 rows, each knows the previous inspection", "in"),
    ("Keep rows with a known count", "61,185 inspections", "step"),
    ("Split by time", "learn on 2022-2024 (45,266) · test on 2025 (15,919)", "step"),
    ("Turn words into 0/1 columns", "one-hot encoding -> 102 input columns", "step"),
    ("Fit three models", "baseline (average) · simple (previous count) · multiple (all inputs)", "step"),
    ("Score on 2025", "MAE 2.45 vs 2.71 for guessing · R² 0.12", "out"),
    ("Check the model", "VIF (overlap) · Breusch-Pagan (error spread) · outliers", "step"),
])
flow("rules", "Part H: association rules method", [
    ("Analytics table from the warehouse", "61,185 inspections with a known violation band", "in"),
    ("Make baskets", "each inspection = 7 items, e.g. Risk=High, Result=Fail, Violations=10+", "step"),
    ("One True/False column per item", "35 items", "step"),
    ("Find frequent item sets (support ≥ 2%)", "", "step"),
    ("Make rules A ⇒ B", "confidence ≥ 30%", "step"),
    ("Keep the useful rules", "lift ≥ 1.3, drop obvious and repeated rules: 275 -> 41 -> 14", "step"),
    ("14 rules explained", "best: 10+ violations ⇒ Fail (69%, lift 3.0)", "out"),
], branch=(3, [("Apriori", "level by level, 1,198 sets", "step"), ("FP-Growth", "tree, no candidates, same 1,198", "step")]))
flow("tree", "Part I: decision tree method", [
    ("Analytics table from the warehouse", "61,737 inspections", "in"),
    ("Target: did it fail?", "1 = Fail, 0 = Pass or Conditional Pass (about 23% fail)", "step"),
    ("Split by time", "train 2022-23 · tune on 2024 · test once on 2025", "step"),
    ("Try 420 settings", "depth, min split, min leaf, pruning · best ROC-AUC on 2024", "step"),
    ("Best tree: Gini, depth 8, min 200 per leaf", "", "step"),
    ("Choose the cut-off on 2024", "0.217 instead of 0.5, to catch more fails", "step"),
    ("Retrain on 2022-24, test on 2025", "AUC 0.635 · catches 61% of fails", "out"),
    ("Explain it", "feature importance, Gini by hand, 3 real paths", "step"),
])
flow("citus", "Part D: distributed warehouse method", [
    ("Start 3 PostgreSQL servers with Citus", "coordinator 5440 · worker 5441 · worker 5442", "in"),
    ("Register the workers", "citus_add_node('localhost', 5441) …", "step"),
    ("Choose the distribution key", "facility_key: 17,084 values, spreads evenly", "step"),
    ("Small tables -> reference tables", "a full copy on every worker", "step"),
    ("Fact table -> distributed table", "32 shards, 16 on each worker", "step"),
    ("Run the same 5 queries on 1 server and on Citus", "61,737 up to 2,000,000 rows", "step"),
    ("Compare", "25 of 25 answers identical · Citus faster only on big data", "out"),
])
flow("stream", "Part E: real-time method", [
    ("producer.py", "replays Oct-Dec 2025: 3,647 inspections, 1 broken test message every 150", "in"),
    ("Kafka", "topic food_inspections holds the messages", "step"),
    ("Spark Structured Streaming", "every 2 seconds: read, parse JSON, check each event", "step"),
    ("Grafana", "live dashboard, refreshes every 5 seconds", "out"),
], branch=(2, [("ClickHouse: inspection_events", "3,647 valid events + window totals", "out"),
               ("ClickHouse: invalid_events", "24 broken events with the reason", "bad")]))
