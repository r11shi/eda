"""Screenshots of real query runs (SQL + result grid, like a query tool) -> docs/images/query_shots/*.png

Every query is executed now against the running warehouses (PostgreSQL 5432, Citus 5440, ClickHouse 8123);
the SQL, the returned rows, the row count and the measured time are drawn as an HTML page and captured with headless Edge.

    python build_docs/make_query_shots.py        (Windows; the project must be running: Start_Project.cmd)
"""
import html
import json
import re
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

import psycopg2
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "images" / "query_shots"
EDGE = next(p for p in [Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
                        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")] if p.exists())
DSN = {"warehouse": "host=127.0.0.1 port=5432 dbname=foodsafety user=foodsafety password=foodsafety",
       "citus": "host=127.0.0.1 port=5440 dbname=foodsafety_citus user=postgres"}
LABEL = {"warehouse": "PostgreSQL · foodsafety @ localhost:5432", "citus": "Citus coordinator · foodsafety_citus @ localhost:5440",
         "clickhouse": "ClickHouse · food @ localhost:8123"}
MAX_ROWS = 14


def business_queries():
    text = (ROOT / "sql" / "06_analytical_queries.sql").read_text(encoding="utf-8")
    for m in re.finditer(r"-- name: (\S+) ([^\n]*)\n(.*?)(?=\n-- name:|\Z)", text, re.S):
        yield m.group(1), m.group(2), m.group(3).strip()


def olap_queries():
    text = (ROOT / "sql" / "07_olap_queries.sql").read_text(encoding="utf-8")
    for m in re.finditer(r"-- ##### (\S+) ([^\n]*)\n(.*?)(?=\n-- ##### |\Z)", text, re.S):
        sql = "\n".join(l for l in m.group(3).splitlines() if not l.startswith("--")).strip()
        yield m.group(1), m.group(2), sql


EXTRA = [  # (name, title, database, sql)
    ("CITUS_nodes", "The three Citus nodes", "citus", "SELECT nodeid, nodename, nodeport, noderole, isactive FROM pg_dist_node ORDER BY nodeid;"),
    ("CITUS_tables", "Distributed and reference tables", "citus",
     "SELECT table_name, citus_table_type, distribution_column, shard_count\nFROM citus_tables ORDER BY citus_table_type, table_name;"),
    ("CITUS_shards", "Shards per worker (2 million rows)", "citus",
     "SELECT nodeport AS worker, count(*) AS shards, pg_size_pretty(sum(shard_size)) AS data\nFROM citus_shards WHERE table_name = 'bench.fact_2000000_facility_key'::regclass\nGROUP BY nodeport ORDER BY nodeport;"),
    ("CH_count", "Valid events in ClickHouse", "clickhouse",
     "SELECT count() AS events, min(event_date) AS first_day, max(event_date) AS last_day\nFROM food.inspection_events"),
    ("CH_rejected", "Rejected events (dead-letter table)", "clickhouse",
     "SELECT reason, count() AS rejected FROM food.invalid_events\nGROUP BY reason ORDER BY rejected DESC"),
    ("CH_results", "Live results by group", "clickhouse",
     "SELECT result_group, count() AS inspections, round(100 * count() / sum(count()) OVER (), 1) AS pct\nFROM food.inspection_events GROUP BY result_group ORDER BY inspections DESC"),
    ("CH_types", "Top facility types (live)", "clickhouse",
     "SELECT facility_group, count() AS inspections, round(100 * avg(is_fail), 1) AS fail_pct\nFROM food.inspection_events GROUP BY facility_group ORDER BY inspections DESC LIMIT 6"),
    ("DW_tables", "Warehouse tables and row counts", "warehouse",
     "SELECT 'dw.fact_inspection' AS table_name, count(*) AS rows FROM dw.fact_inspection\n"
     "UNION ALL SELECT 'dw.fact_facility_annual_inspection_performance', count(*) FROM dw.fact_facility_annual_inspection_performance\n"
     "UNION ALL SELECT 'dw.dim_date', count(*) FROM dw.dim_date UNION ALL SELECT 'dw.dim_facility', count(*) FROM dw.dim_facility\n"
     "UNION ALL SELECT 'dw.dim_inspection_type', count(*) FROM dw.dim_inspection_type UNION ALL SELECT 'dw.dim_result', count(*) FROM dw.dim_result\n"
     "UNION ALL SELECT 'dw.dim_location', count(*) FROM dw.dim_location UNION ALL SELECT 'mart.food_inspection_analytics_mart', count(*) FROM mart.food_inspection_analytics_mart;"),
    ("DW_mart", "The analytics mart (each row knows the previous inspection)", "warehouse",
     "SELECT inspection_date, inspection_type, result_group, violation_count,\n       prior_inspection_result, prior_violation_count, days_since_prior_inspection\n"
     "FROM mart.food_inspection_analytics_mart WHERE facility = 'JERK MAN'\nORDER BY inspection_date LIMIT 6;"),
]


def run(db, sql):
    t0 = time.perf_counter()
    if db == "clickhouse":
        url = "http://127.0.0.1:8123/?" + urllib.parse.urlencode({"default_format": "JSONCompact"})
        data = json.loads(urllib.request.urlopen(urllib.request.Request(url, data=sql.encode())).read())
        cols, rows = [m["name"] for m in data["meta"]], data["data"]
    else:
        con = psycopg2.connect(DSN[db]); cur = con.cursor()
        statements = [s for s in sql.split(";") if s.strip()]
        for s in statements:
            cur.execute(s)
        cols, rows = [d[0] for d in cur.description], cur.fetchall()
        con.close()
    return cols, rows, (time.perf_counter() - t0) * 1000


def fmt(v):
    if v is None:
        return '<span class="null">[null]</span>'
    if isinstance(v, float):
        v = round(v, 4)
    return html.escape(str(v))


CSS = """body{margin:0;background:#fff;font:14px "Segoe UI",system-ui,sans-serif;color:#222}
.w{width:1180px;border:1px solid #c9ced6;border-radius:6px;overflow:hidden}
.bar{background:#326690;color:#fff;padding:8px 14px;font-size:13px;display:flex;justify-content:space-between}
.bar b{font-weight:600}.tab{background:#f3f5f8;border-bottom:1px solid #d8dde4;padding:6px 14px;font-size:12px;color:#555}
pre{margin:0;padding:12px 16px;font:13.5px/1.5 Consolas,monospace;background:#fbfcfd;white-space:pre-wrap;border-bottom:1px solid #d8dde4;color:#1f2d3d}
.kw{color:#0b4fa3;font-weight:600}.str{color:#a3420b}.cm{color:#6a8a5a}
table{border-collapse:collapse;font-size:13px;min-width:100%}
th{background:#eef1f5;text-align:left;padding:6px 12px;border:1px solid #d8dde4;font-weight:600}
th small{display:block;font-weight:400;color:#888;font-size:11px}
td{padding:5px 12px;border:1px solid #e3e7ec;white-space:nowrap}td.n{color:#888;background:#f7f8fa;text-align:right}
.null{color:#aaa;font-style:italic}.more td{color:#888;font-style:italic}
.foot{background:#f3f5f8;border-top:1px solid #d8dde4;padding:6px 14px;font-size:12px;color:#2e7d32}"""
KW = r"\b(SELECT|FROM|WHERE|GROUP BY|ORDER BY|JOIN|USING|ON|AS|AND|OR|LIMIT|UNION ALL|ROLLUP|CUBE|GROUPING SETS|FILTER|COUNT|SUM|AVG|ROUND|COALESCE|CASE|WHEN|THEN|ELSE|END|WITH|OVER|PARTITION BY|LAG|DESC|ASC|HAVING|IN|NOT|IS|NULL|DISTINCT|LEFT|count|sum|avg|round|coalesce|min|max)\b"


def highlight(sql):
    s = html.escape(sql)
    s = re.sub(r"('[^']*')", r'<span class="str">\1</span>', s)
    return re.sub(KW, r'<span class="kw">\1</span>', s)


def page(name, title, db, sql, cols, rows, ms):
    shown = rows[:MAX_ROWS]
    body = "".join(f'<tr><td class="n">{i + 1}</td>' + "".join(f"<td>{fmt(v)}</td>" for v in r) + "</tr>" for i, r in enumerate(shown))
    if len(rows) > MAX_ROWS:
        body += f'<tr class="more"><td class="n">…</td><td colspan="{len(cols)}">{len(rows) - MAX_ROWS} more rows</td></tr>'
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body><div class="w">'
            f'<div class="bar"><b>{html.escape(name)} · {html.escape(title)}</b><span>{LABEL[db]}</span></div>'
            f'<div class="tab">Query</div><pre>{highlight(sql)}</pre><div class="tab">Data Output</div>'
            f'<table><tr><th></th>' + "".join(f"<th>{html.escape(c)}</th>" for c in cols) + f"</tr>{body}</table>"
            f'<div class="foot">Successfully run. Total query runtime: {ms:.0f} msec. {len(rows)} rows returned.</div></div></body></html>')


def capture(html_text, out, tmp, key):
    src = tmp / f"{key}.html"; src.write_text(html_text, encoding="utf-8")
    raw = tmp / f"{key}.png"
    for attempt in range(3):
        subprocess.run([str(EDGE), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                        f"--user-data-dir={tmp / f'ud_{key}_{attempt}'}", "--window-size=1220,2400",
                        "--force-device-scale-factor=1.5", f"--screenshot={raw}", src.as_uri()], timeout=120, capture_output=True)
        if raw.exists():
            break
    im = Image.open(raw).convert("RGB")
    bbox = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255))).point(lambda v: 255 if v > 8 else 0).getbbox()
    im.crop((max(bbox[0] - 6, 0), max(bbox[1] - 6, 0), min(bbox[2] + 6, im.width), min(bbox[3] + 6, im.height))).save(out, optimize=True)


OUT.mkdir(parents=True, exist_ok=True)
tmp = Path(tempfile.mkdtemp())
jobs = [(n, t, "warehouse", s) for n, t, s in business_queries()] + [(n, t, "warehouse", s) for n, t, s in olap_queries()] + EXTRA
only_missing = "--missing" in __import__("sys").argv
for name, title, db, sql in jobs:
    if only_missing and (OUT / f"{name}.png").exists():
        continue
    try:
        cols, rows, ms = run(db, sql)
    except Exception as e:
        print(f"{name}: FAILED {str(e)[:120]}")
        continue
    capture(page(name, title, db, sql, cols, rows, ms), OUT / f"{name}.png", tmp, name)
    print(f"{name}: {len(rows)} rows, {ms:.0f} ms")
