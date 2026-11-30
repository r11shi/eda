"""The presentation (19 slides), following the assignment document part by part (A-J, the 10 business questions, OLAP, dashboard,
findings, models, three warehouses), with a real screenshot for every item -> deliverables/Food_Safety_Slides.html

Arrow keys / space / click = next slide, F = full screen. Printing the page gives one slide per page (used for the PDF and PPTX).
    python build_docs/build_slides.py
Screenshots come from: build_docs/make_query_shots.py (query outputs), build_docs/make_notebook_shots.py (notebook outputs),
docs/images/screens (dashboard, Grafana, ETL console) and docs/images/diagrams (diagrams).
"""
import base64
import io
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "docs" / "images"


def svg(name):
    return f'<div class="svg">{(IMG / "diagrams" / f"{name}.svg").read_text(encoding="utf-8")}</div>'


def img(rel, cap=""):
    im = Image.open(IMG / rel).convert("RGB")
    im.thumbnail((1700, 1700))
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=88, optimize=True)
    c = f"<figcaption>{cap}</figcaption>" if cap else ""
    return f'<figure><img alt="" src="data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode()}">{c}</figure>'


def ul(*items):
    return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def stats(*items):
    return '<div class="stats">' + "".join(f'<div class="stat"><b>{a}</b><span>{b}</span></div>' for a, b in items) + "</div>"


def slide(kicker, title, body, cls=""):
    return f'<section class="slide {cls}"><div class="kicker">{kicker}</div><h2>{title}</h2><div class="body">{body}</div></section>'


def shots(kicker, title, points, figs, layout="col", left="27%"):
    """Text on the left, screenshots on the right. layout: col = stacked, row = side by side, grid = 2 x 2."""
    return slide(kicker, title, f'<div class="split" style="grid-template-columns:{left} 1fr"><div class="txt">{points}</div>'
                                f'<div class="figs {layout}">{"".join(figs)}</div></div>')


def band(kicker, title, points, figs):
    """Key answer as one strip under the title, screenshots across the full width (2 side by side, or 2 stacked + 1 large)."""
    layout = "g3" if len(figs) == 3 else "row"
    pts = "".join(f"<span>{p}</span>" for p in points)
    return slide(kicker, title, f'<div class="answer">{pts}</div><div class="figs {layout} fullh">{"".join(figs)}</div>')


def full(kicker, title, figs, layout="row", note=""):
    n = f'<p class="note">{note}</p>' if note else ""
    return slide(kicker, title, f'<div class="figs {layout} fullh">{"".join(figs)}</div>{n}')


def table(head, rows):
    return ("<table><thead><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table>")


Q = "query_shots/"
N = "notebook_shots/"
S = []

# 1 ------------------------------------------------------------------ title
S.append('''<section class="slide cover"><div class="kicker">Exploratory Data Analytics (PEC) · Department of Computer Engineering · 2026-27</div>
<h1>Food Safety &amp; Restaurant<br>Inspection Analytics</h1>
<p class="sub">Batch, distributed and real-time data warehouse with OLAP, dashboard analytics and predictive data mining</p>
<div class="team"><div><b>Aryan Tandale</b><span>202502040013 · Part A</span></div><div><b>Omkar Patil</b><span>202502040010 · Parts B, C, F</span></div>
<div><b>Vishwaraj Savairam</b><span>202502040035 · Parts G, H</span></div><div><b>Rushikesh Maddewad</b><span>202502040037 · Parts I, D, E, J</span></div></div>
<p class="guide">Guide: <b>Mrs. Shubhangi Kale</b> · Source code: github.com/r11shi/eda</p></section>''')

# 2 ------------------------------------------------------------------ dataset + architecture
S.append(slide("Dataset and architecture", "Chicago Food Inspections, one integrated lifecycle",
    '<div class="split" style="grid-template-columns:0.9fr 1.3fr"><div>' + table(["Item", "Value"], [
        ["Source", "City of Chicago / CDPH (data portal 4ijn-s7e5)"],
        ["Period", "1 Jan 2022 – 31 Dec 2025"], ["Rows", "73,630 raw → 61,737 inspections"],
        ["Batch DW", "PostgreSQL star schema"], ["Distributed DW", "Citus, 1 coordinator + 2 workers"],
        ["Real-time DW", "Kafka → Spark → ClickHouse → Grafana"],
        ["Dashboard", "BI-style HTML report (instead of Power BI)"]]) + "</div><div>" + svg("pipeline") + "</div></div>"))

# 3 ------------------------------------------------------------------ Part A
S.append(shots("Part A · Profiling and curation", "Every problem: count, treatment, reason",
    table(["Problem", "Rows", "Treatment"], [["Duplicate reports", "29", "removed"], ["Risk code 'All'", "38", "→ Unknown"],
        ["Facility type spellings", "217", "→ 7 groups"], ["Fail without violation text", "552", "count = unknown"],
        ["Not a real inspection", "11,864", "kept, not counted"], ["Extreme counts (10+)", "2,686", "kept, flagged"]]),
    [img(N + "a1_profiling_values.png"), img(N + "a2_counts_before_after.png")], "row", left="34%"))

# 4 ------------------------------------------------------------------ EDA
S.append(band("Part A · EDA", "Numerical, categorical, temporal, geographic, outcome",
    ["Violations: mean 3.77, median 3, skew 1.64", "23.1% fail; complaints fail most", "Fail rate 24.9% → 21.1%", "No stable season"],
    [img(N + "a3_summary_statistics.png"), img(N + "a8_categories.png"), img(N + "a4_time_trends.png")]))

# 5 ------------------------------------------------------------------ Part B
S.append(shots("Part B · Dimensional model", "Grain, star schema, fact constellation",
    ul("<b>Grain:</b> one completed inspection, one facility, one date", "5 dimensions, surrogate keys, Unknown row 0",
       "2nd fact: facility × year → <b>fact constellation</b>", "Star vs snowflake: 3 vs 9 joins, about <b>2× faster</b> → star chosen"),
    [svg("schema_er")], left="30%"))

# 6 ------------------------------------------------------------------ Part C
S.append(band("Part C · Batch DW and ETL", "Initial load, incremental load, validation",
    ["Initial Jan 2022 – Nov 2025: <b>60,608</b>", "Incremental Dec 2025: <b>1,129</b> (no rebuild)", "5 checks = <b>0</b>", "Indexes ≈ 10× faster"],
    [img("screens/psql_load_audit.png"), img("screens/psql_checks.png")]))

# 7-8 ---------------------------------------------------------------- business questions
S.append(slide("Business questions 1-4", "Volume, facility types, result rates, risk",
    '<div class="answer"><span>Q1: 14,281 → 16,052 a year</span><span>Q2: restaurants 69.5%</span><span>Q3: fail 24.9% → 21.1%</span><span>Q4: risk barely changes the fail rate</span></div>'
    f'<div class="figs grid fullh">{img(Q + "Q1a.png")}{img(Q + "Q2.png")}{img(Q + "Q3.png")}{img(Q + "Q4.png")}</div>'))
S.append(slide("Business questions 5-8", "Inspection types, violations, areas, repeat inspections",
    '<div class="answer"><span>Q5: complaints fail 37.6%</span><span>Q6: fails 6.9 vs passes 2.3 violations</span><span>Q7: ZIP 60617 highest rate</span><span>Q8: 79% pass after a fail</span></div>'
    f'<div class="figs grid fullh">{img(Q + "Q5.png")}{img(Q + "Q6a.png")}{img(Q + "Q7b.png")}{img(Q + "Q8b.png")}</div>'))

# 9 ------------------------------------------------------------------ OLAP
S.append(slide("Part F · OLAP", "Roll-up, slice / dice, pivot, CUBE",
    '<div class="answer"><span>Roll-up: month → quarter → year</span><span>Drill-down: group → type → shop</span><span>Dice: 2024-25 + south + 2 groups</span><span>Pivot: results as columns</span></div>'
    f'<div class="figs grid fullh">{img(Q + "R1.png")}{img(Q + "C1.png")}{img(Q + "P1.png")}{img(Q + "G1.png")}</div>'))

# 10 ----------------------------------------------------------------- dashboard
S.append(full("Part F · Dashboard", "BI-style dashboard from the warehouse", [img("screens/dashboard_overview.png"), img("screens/dashboard_geo.png")],
    note="Executive KPIs, facility & risk, locations, inspections, data mining. Built from PostgreSQL with Python + Plotly: free, no licence, opens in any browser."))

# 11 ----------------------------------------------------------------- findings
S.append(slide("Ten findings", "Evidence → recommendation", table(["#", "Finding", "Recommendation"], [
    ["1", "Volume +12%, no stable season", "plan 1,300 – 1,650 a month"], ["2", "Restaurants get 7 of 10 inspections", "focus training there"],
    ["3", "Fail rate 24.9% → 21.1%", "keep the approach"], ["4", "Risk barely changes fail rate", "don't rely on risk alone"],
    ["5", "Complaints fail 37.6%", "triage complaints first"], ["6", "Fails cite 3× violations", "guidance on top 5 rules"],
    ["7", "High-rate ZIPs ≠ high-count ZIPs", "rate for outreach, count for capacity"], ["8", "79% pass after a fail", "keep 13-day follow-up"],
    ["9", "10+ violations ⇒ 69% fail", "early re-inspection trigger"], ["10", "Only weakly predictable", "models rank, not decide"]]), cls="small"))

# 12 ----------------------------------------------------------------- regression
S.append(band("Part G · Regression", "Predict ViolationCount (train 2022-24, test 2025)",
    ["Simple: 2.737 + 0.209 × previous", "Multiple: MAE <b>2.45</b> vs 2.71, R² <b>0.12</b>", "No leakage, chronological split"],
    [img(N + "v3_regression_scores.png"), img(N + "v9_diagnostics.png"), img(N + "v2_simple_regression.png")]))

# 13 ----------------------------------------------------------------- association
S.append(band("Part H · Association rules (Q9)", "Apriori and FP-Growth, support / confidence / lift",
    ["7-item baskets, min support 2%", "Both: same <b>1,198</b> itemsets", "<b>10+ violations ⇒ Fail</b> 69%, lift 3.0"],
    [img(N + "v4_apriori.png"), img(N + "v5_fpgrowth_compare.png"), img(N + "v13_final_rules.png")]))

# 14 ----------------------------------------------------------------- decision tree
S.append(band("Part I · Decision tree (Q10)", "Will an inspection fail? CART with Gini",
    ["Depth 8, ≥ 200 per leaf (420 settings tried)", "AUC <b>0.635</b>, recall 61% at cut-off 0.217", "Top clue: previous inspection failed"],
    [img(N + "r2_final_scores.png"), img(N + "r3_confusion_roc.png"), img(N + "r5_tree.png")]))

# 15 ----------------------------------------------------------------- Citus
S.append(band("Part D · Distributed DW", "Citus: 32 shards by facility_key",
    ["Key: facility_key (even spread; location and date skewed)", "25 / 25 answers identical", "Slower on small data, faster at 2M rows"],
    [img(Q + "CITUS_nodes.png"), img(Q + "CITUS_shards.png"), img("citus_vs_centralized.png")]))

# 16 ----------------------------------------------------------------- real time
S.append(band("Part E · Real-time DW (replay simulation)", "Kafka → Spark → ClickHouse → Grafana",
    ["3,647 events replayed from Oct – Dec 2025", "24 / 24 broken events rejected", "≈ 1.8 s to the dashboard"],
    [img(Q + "CH_count.png"), img(Q + "CH_rejected.png"), img("screens/grafana_realtime.png")]))

# 17 ----------------------------------------------------------------- comparison
S.append(slide("Part J · Architecture comparison", "Hybrid recommendation", table(["", "Batch", "Distributed", "Real-time"], [
    ["Latency", "after each load", "after each load", "≈ 1.8 s"], ["Best for", "history, reports", "very large data", "live monitoring"],
    ["Performance", "ms on 61,737 rows", "faster from ~500K rows", "15 – 17 ms KPIs"], ["Effort", "low", "medium", "high (4 services)"]])
    + '<p class="rec"><b>Recommendation:</b> batch warehouse as the main system; real-time layer for live monitoring; Citus only when data outgrows one server. '
      'Triage complaints, re-inspect early after 10+ violations, use models to rank.</p>'))

# 18 ----------------------------------------------------------------- demo
S.append(slide("Live demonstration", "Project Hub · http://localhost:8000", ul(
    "Start_Project.cmd starts PostgreSQL, Citus, Kafka, Spark, ClickHouse, Grafana, JupyterLab and opens the hub",
    "Dashboard → PostgreSQL / Citus queries → notebooks",
    "Replay the stream → Grafana and ClickHouse update live")))

# 19 ----------------------------------------------------------------- end
S.append('<section class="slide cover end"><h1>Thank you</h1><p class="sub">Questions?</p></section>')

CSS = """
:root{--bg:#f4efe6;--card:#fffdf8;--ink:#1f2430;--mute:#5b6070;--line:#e2dbcd;--acc:#2747a8;
 --d-ink:#1f2430;--d-mute:#5b6070;--d-box:#fffdf8;--d-line:#cfc6b4;--d-acc:#2747a8;--d-acc2:#1f8a5b;--d-warm:#c2542d;--d-tint:#e6ebf8;--d-tint2:#e3f1e9;--d-tint3:#f8e6de;
 --serif:Georgia,"Times New Roman",serif;--sans:"Segoe UI",Inter,system-ui,sans-serif;--mono:Consolas,monospace}
*{box-sizing:border-box}html,body{margin:0;height:100%;background:#2a2c31}body{font-family:var(--sans);color:var(--ink)}
.deck{position:relative;width:100vw;height:100vh;display:flex;align-items:center;justify-content:center;overflow:hidden}
.slide{position:absolute;width:1280px;height:720px;background:var(--bg);padding:34px 46px 28px;display:none;flex-direction:column;transform-origin:center;box-shadow:0 10px 40px rgba(0,0,0,.35)}
.slide.on{display:flex}
.kicker{font:600 12px/1 var(--sans);letter-spacing:.14em;text-transform:uppercase;color:var(--acc)}
h1,h2{font-family:var(--serif);font-weight:400;margin:8px 0 16px;text-wrap:balance}h2{font-size:32px;line-height:1.12}h1{font-size:60px;line-height:1.05}
.body{flex:1;min-height:0;display:flex;flex-direction:column}
.split{display:grid;gap:22px;height:100%;min-height:0}.split>div{min-width:0;min-height:0}
.txt ul{font-size:18px;line-height:1.42}ul{margin:0;padding-left:22px;font-size:20px;line-height:1.45}li{margin:0 0 10px}li::marker{color:var(--acc)}
code{font:15px var(--mono);background:#e9e3d6;padding:1px 5px;border-radius:4px}
.figs{display:flex;gap:10px;height:100%;min-height:0}.figs.col{flex-direction:column}.figs.row{flex-direction:row}
.figs.grid{display:grid;grid-template-columns:1fr 1fr;grid-auto-rows:minmax(0,1fr)}
.figs.g3{display:grid;grid-template-columns:1fr 1fr;grid-template-rows:minmax(0,1fr) minmax(0,1fr)}.figs.g3>:nth-child(3){grid-column:2;grid-row:1/3}
.answer{display:flex;flex-wrap:wrap;gap:8px 10px;margin:-4px 0 12px}.answer span{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--acc);border-radius:6px;padding:6px 12px;font-size:16.5px}
.figs>figure,.figs>.svg{flex:1 1 0;min-height:0;min-width:0;margin:0;display:flex;flex-direction:column;background:#fff;border:1px solid var(--line);border-radius:8px;padding:6px;overflow:hidden}
.figs figure img{flex:1;min-height:0;width:100%;height:100%;object-fit:contain}
.figs .svg svg{width:100%;height:100%}
.split>div>.svg{height:100%;background:#fff;border:1px solid var(--line);border-radius:8px;padding:8px}.split>div>.svg svg{width:100%;height:100%}
.split>div>figure{margin:0;height:100%;background:#fff;border:1px solid var(--line);border-radius:8px;padding:6px}.split>div>figure img{width:100%;height:100%;object-fit:contain}
figcaption{font-size:12px;color:var(--mute)}
.fullh{flex:1}.note{margin:8px 0 0;font-size:15px;color:var(--mute)}
.stats{display:grid;grid-template-columns:1fr 1fr;gap:12px}.stat{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.stat b{display:block;font:400 32px/1.1 var(--serif);color:var(--acc)}.stat span{color:var(--mute);font-size:14px}
table{border-collapse:collapse;width:100%;font-size:16px;background:var(--card)}th,td{text-align:left;padding:8px 12px;border-bottom:1px solid var(--line);vertical-align:top}
th{background:var(--acc);color:#fff;font-weight:600}td:first-child{font-weight:600}
.small table{font-size:14.5px}.small th,.small td{padding:6px 10px}
.cover{justify-content:space-between;background:var(--acc);color:#fff;padding:48px 60px}.cover .kicker{color:#c9d5ff}.cover h1{color:#fff;margin-top:20px}
.cover .sub{font-size:21px;color:#dfe6ff;margin:0;max-width:900px}.team{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
.team div{background:rgba(255,255,255,.1);border-radius:10px;padding:12px 14px}.team b{display:block;font-size:17px}.team span{color:#c9d5ff;font-size:13px}
.guide{margin:0;font-size:16px;color:#dfe6ff}.end{justify-content:center;align-items:center;text-align:center}
.rec{font-size:17px;margin-top:16px;padding:12px 16px;background:#e6ebf8;border-radius:10px}
.nav{position:fixed;bottom:12px;right:16px;color:#bbb;font:13px var(--sans)}
.pno{position:absolute;right:22px;bottom:12px;font-size:11px;color:var(--mute)}
@media print{html,body{background:none}.deck{display:block;width:auto;height:auto}.slide{display:flex!important;position:relative;transform:none!important;box-shadow:none;break-after:page}.nav{display:none}@page{size:1280px 720px;margin:0}}
"""
JS = """
const slides=[...document.querySelectorAll('.slide')];let i=0;
slides.forEach((s,k)=>{if(k)s.insertAdjacentHTML('beforeend',`<div class="pno">${k+1}</div>`)});
function fit(){const s=Math.min(innerWidth/1280,innerHeight/720)*0.96;slides.forEach(x=>x.style.transform=`scale(${s})`)}
function show(n){i=Math.max(0,Math.min(slides.length-1,n));slides.forEach((x,k)=>x.classList.toggle('on',k===i));document.querySelector('.nav').textContent=`${i+1} / ${slides.length}   ←  →   F = full screen`;history.replaceState(null,'','#'+(i+1))}
addEventListener('keydown',e=>{if(['ArrowRight','PageDown',' '].includes(e.key))show(i+1);else if(['ArrowLeft','PageUp'].includes(e.key))show(i-1);else if(e.key==='Home')show(0);else if(e.key==='End')show(slides.length-1);else if(e.key==='f'||e.key==='F'){document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen().catch(()=>{})}});
document.querySelector('.deck').addEventListener('click',e=>show(e.clientX<innerWidth/3?i-1:i+1));
addEventListener('resize',fit);fit();show((parseInt(location.hash.slice(1))||1)-1);
"""
html = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>Food Safety Analytics - Slides</title><style>{CSS}</style></head><body><div class="deck">{"".join(S)}</div><div class="nav"></div>'
        f'<script>{JS}</script></body></html>')
out = ROOT / "deliverables" / "Food_Safety_Slides.html"
out.write_text(html, encoding="utf-8")
print("written", out.relative_to(ROOT), len(S), "slides", f"{len(html) / 1e6:.1f} MB")
