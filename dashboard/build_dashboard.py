"""Part F - the project dashboard: one self-contained HTML page (open it by double-clicking, no server needed).

The charts read the PostgreSQL warehouse (schema dw) and are drawn with Apache ECharts (dashboard/vendor/echarts.min.js,
embedded in the page so it also works offline). Pages: Overview, Facilities and risk, Locations, Inspections and violations
(the four sections the brief asks for), Data mining (regression, association rules, decision tree) and The three warehouses.

    python dashboard/build_dashboard.py       ->  dashboard/food_safety_dashboard.html
"""
import base64
import json
import math
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
IMG, RES = ROOT / "docs" / "images", ROOT / "results"
sys.path.insert(0, str(ROOT / "etl"))
from config import connect  # noqa: E402

conn = connect()


def q(sql):
    """Run a query on the warehouse and return a DataFrame (numbers as numbers)."""
    cur = conn.cursor(); cur.execute(sql)
    df = pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])
    for c in df.columns:
        if c not in ("zip", "license_number"):
            try:
                df[c] = pd.to_numeric(df[c])
            except (ValueError, TypeError):
                pass
    return df

# true blue theme (same blue as the presentation); green / amber / red = pass / conditional / fail
BLUE, BLUE2, TEAL, SKY = "#2747a8", "#4f6fe0", "#02b2af", "#2e96ff"
GREEN, ORANGE, RED, GREY = "#10b981", "#f5a524", "#f04461", "#cbd5e1"
INK, MUTE = "#0f172a", "#64748b"
RES_COLORS = {"Pass": GREEN, "Conditional Pass": ORANGE, "Fail": RED}

# keyline icons (24x24, 1.75 stroke, no fill) in the style of Lucide
_P = {
    "overview": '<rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/>',
    "facility": '<path d="M3 9l1.5-5h15L21 9"/><path d="M3 9a3 3 0 0 0 6 0a3 3 0 0 0 6 0a3 3 0 0 0 6 0"/><path d="M5 11.5V20h14v-8.5"/><path d="M10 20v-5h4v5"/>',
    "geo": '<path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
    "insp": '<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4V3h6v1"/><path d="M9 13l2 2 4-4"/>',
    "mining": '<path d="M12 3l1.8 4.7L18.5 9.5l-4.7 1.8L12 16l-1.8-4.7L5.5 9.5l4.7-1.8z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"/>',
    "dw": '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v6c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/><path d="M4 11v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "refresh": '<path d="M20 11a8 8 0 0 0-14.9-3M4 4v4h4"/><path d="M4 13a8 8 0 0 0 14.9 3M20 20v-4h-4"/>',
    "chart": '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    "more": '<circle cx="12" cy="5" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="12" cy="19" r="1"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.5 2.5L16 9.5"/>',
    "x": '<circle cx="12" cy="12" r="9"/><path d="M9 9l6 6M15 9l-6 6"/>',
    "alert": '<path d="M10.3 3.9L2.4 18a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4M12 17h.01"/>',
    "list": '<path d="M9 6h11M9 12h11M9 18h11"/><path d="M4 6h.01M4 12h.01M4 18h.01"/>',
    "activity": '<path d="M22 12h-4l-3 8-6-16-3 8H2"/>',
    "home": '<path d="M3 10.5L12 3l9 7.5"/><path d="M5 9v12h14V9"/>',
    "leaf": '<path d="M5 19c0-8 5-14 15-15c0 10-6 15-14 15"/><path d="M5 19l8-8"/>',
    "file": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h6"/>',
    "panel": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16"/>',
}


def ic(name, size=18):
    return (f'<svg class="ic" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{_P[name]}</svg>')

# ------------------------------------------------------------------ data (SQL on the star schema)
kpi = q("""SELECT count(*) inspections, sum(pass_count) passes, sum(conditional_pass_count) conditional, sum(fail_count) fails,
                  sum(violation_count) violations, sum(high_violation_flag) high_violation FROM dw.fact_inspection""").iloc[0]
yearly = q("""SELECT d.year, count(*) inspections, 100.0*sum(f.fail_count)/count(*) fail_rate FROM dw.fact_inspection f JOIN dw.dim_date d USING (date_key) GROUP BY 1 ORDER BY 1""")
ftypes = q("""SELECT fa.facility_type, count(*) inspections FROM dw.fact_inspection f JOIN dw.dim_facility fa USING (facility_key) GROUP BY 1 ORDER BY 2 DESC LIMIT 10""")
fgroups = q("""SELECT fa.facility_group, count(*) inspections, 100.0*sum(f.fail_count)/count(*) fail_rate FROM dw.fact_inspection f JOIN dw.dim_facility fa USING (facility_key) GROUP BY 1 ORDER BY 2 DESC""")
risk = q("""SELECT fa.risk_group, r.result_group, count(*) n FROM dw.fact_inspection f JOIN dw.dim_facility fa USING (facility_key) JOIN dw.dim_result r USING (result_key) GROUP BY 1, 2""")
bands = q("""SELECT CASE WHEN violation_count IS NULL THEN 'Unknown' WHEN violation_count = 0 THEN 'None (0)' WHEN violation_count <= 2 THEN 'Low (1-2)' WHEN violation_count <= 5 THEN 'Medium (3-5)'
                       WHEN violation_count <= 9 THEN 'High (6-9)' ELSE 'Very High (10+)' END AS band, count(*) n FROM dw.fact_inspection GROUP BY 1""")
repeat = q("""WITH seq AS (SELECT f.fail_count, row_number() OVER (PARTITION BY f.facility_key ORDER BY f.date_key, f.inspection_id) n
                FROM dw.fact_inspection f JOIN dw.dim_facility fa USING (facility_key) WHERE fa.facility_id_source = 'License')
             SELECT CASE WHEN n >= 4 THEN '4th or later' WHEN n = 3 THEN '3rd' WHEN n = 2 THEN '2nd' ELSE '1st' END AS inspection_number, count(*) inspections,
                    100.0*sum(fail_count)/count(*) fail_rate FROM seq GROUP BY 1 ORDER BY 1""")
area = q("""SELECT l.geographic_area_group area, count(*) inspections, 100.0*sum(f.fail_count)/count(*) fail_rate FROM dw.fact_inspection f JOIN dw.dim_location l USING (location_key) GROUP BY 1 ORDER BY 2 DESC""")
zips = q("""SELECT l.zip, count(*) inspections, 100.0*sum(f.fail_count)/count(*) fail_rate, avg(f.violation_count) avg_violations
              FROM dw.fact_inspection f JOIN dw.dim_location l USING (location_key) WHERE l.zip <> 'Unknown' GROUP BY 1""")
cells = q("""SELECT round(s.latitude / 0.01) * 0.01 AS lat, round(s.longitude / 0.01) * 0.01 AS lon, count(*) inspections, 100.0*sum(f.fail_count)/count(*) fail_rate, avg(f.violation_count) avg_violations
               FROM dw.fact_inspection f JOIN staging.inspection_stg s ON s.inspection_id = f.inspection_id AND s.reject_reason IS NULL
              WHERE s.latitude IS NOT NULL GROUP BY 1, 2 HAVING count(*) >= 5""")
itype = q("""SELECT t.inspection_type_group grp, count(*) inspections, 100.0*sum(f.fail_count)/count(*) fail_rate FROM dw.fact_inspection f JOIN dw.dim_inspection_type t USING (inspection_type_key) GROUP BY 1 ORDER BY 2 DESC""")
results = q("""SELECT r.result_group, count(*) n FROM dw.fact_inspection f JOIN dw.dim_result r USING (result_key) GROUP BY 1""")
monthly = q("""SELECT d.year, d.month, count(*) inspections, 100.0*sum(f.fail_count)/count(*) fail_rate FROM dw.fact_inspection f JOIN dw.dim_date d USING (date_key) GROUP BY 1, 2 ORDER BY 1, 2""")
heat_fg = q("""SELECT fa.facility_group, d.quarter, d.year, 100.0*sum(f.fail_count)/count(*) fail_rate FROM dw.fact_inspection f JOIN dw.dim_date d USING (date_key) JOIN dw.dim_facility fa USING (facility_key)
                WHERE fa.facility_group IN ('Restaurant & Food Service','Retail Food & Grocery','Schools & Childcare') GROUP BY 1, 2, 3""")

# ------------------------------------------------------------------ chart helpers (ECharts options, styled like MUI X Charts)
def grad(top, bottom):
    return {"type": "linear", "x": 0, "y": 0, "x2": 0, "y2": 1, "colorStops": [{"offset": 0, "color": top}, {"offset": 1, "color": bottom}]}


def hgrad(left, right):
    return {"type": "linear", "x": 0, "y": 0, "x2": 1, "y2": 0, "colorStops": [{"offset": 0, "color": left}, {"offset": 1, "color": right}]}


def r1(v):
    return None if v is None or (isinstance(v, float) and math.isnan(v)) else round(float(v), 1)


def lst(s):
    return [x.item() if hasattr(x, "item") else x for x in s]


VAL = {"type": "value", "axisLine": {"show": False}, "axisTick": {"show": False}, "axisLabel": {"color": MUTE},
       "splitLine": {"lineStyle": {"color": "#e9edf5", "type": [4, 4]}}}
CAT = {"type": "category", "axisLine": {"lineStyle": {"color": "#dbe2ee"}}, "axisTick": {"show": False}, "axisLabel": {"color": MUTE}}


def opt(**kw):
    o = {"grid": {"left": 6, "right": 14, "top": 28, "bottom": 34, "containLabel": True},
         "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow", "shadowStyle": {"color": "rgba(39,71,168,.06)"}}},
         "legend": {"bottom": 0, "icon": "circle", "itemWidth": 9, "itemHeight": 9, "itemGap": 18, "textStyle": {"color": "#475569"}}}
    o.update(kw)
    return o


def bar_line(x, counts, rate, rmax=35, bar_name="Inspections"):
    """Bars = number of inspections (left axis), line = fail rate % (right axis)."""
    return opt(xAxis={**CAT, "data": lst(x)},
               yAxis=[{**VAL, "name": "", "axisLabel": {"color": MUTE, "formatter": "{value}"}},
                      {**VAL, "max": rmax, "splitLine": {"show": False}, "axisLabel": {"color": MUTE, "formatter": "{value}%"}}],
               series=[{"name": bar_name, "type": "bar", "data": lst(counts), "barMaxWidth": 42,
                        "itemStyle": {"color": grad("#6f8cf0", BLUE), "borderRadius": [8, 8, 2, 2]}, "emphasis": {"itemStyle": {"color": BLUE}}},
                       {"name": "Fail rate %", "type": "line", "yAxisIndex": 1, "data": [r1(v) for v in rate], "smooth": 0.35,
                        "symbol": "circle", "symbolSize": 8, "lineStyle": {"width": 3, "color": TEAL},
                        "itemStyle": {"color": "#fff", "borderColor": TEAL, "borderWidth": 2.5},
                        "areaStyle": {"color": grad("rgba(2,178,175,.18)", "rgba(2,178,175,0)")}}])


def area_line(x, y, name, color=BLUE, suffix=""):
    return opt(xAxis={**CAT, "data": lst(x), "boundaryGap": False},
               yAxis={**VAL, "scale": True, "axisLabel": {"color": MUTE, "formatter": "{value}" + suffix}},
               tooltip={"trigger": "axis"}, legend={"show": False},
               series=[{"name": name, "type": "line", "data": [r1(v) for v in y], "smooth": 0.4, "showSymbol": False,
                        "lineStyle": {"width": 2.5, "color": color}, "itemStyle": {"color": color},
                        "areaStyle": {"color": grad(color + "40", color + "00")}}])


def hbar(labels, values, color=BLUE, suffix="", decimals=1, colors=None):
    vals = [round(float(v), decimals) if decimals else int(v) for v in values]
    if colors:
        vals = [{"value": v, "itemStyle": {"color": hgrad(c + "99", c)}} for v, c in zip(vals, colors)]
    return opt(grid={"left": 6, "right": 54, "top": 6, "bottom": 6, "containLabel": True}, legend={"show": False},
               tooltip={"trigger": "item", "formatter": "{b}: {c}" + suffix},
               xAxis={**VAL, "axisLabel": {"show": False}}, yAxis={**CAT, "data": lst(labels), "axisLine": {"show": False}},
               series=[{"type": "bar", "data": vals, "barMaxWidth": 16, "showBackground": True,
                        "backgroundStyle": {"color": "#f1f4fa", "borderRadius": 8},
                        "itemStyle": {"color": hgrad(color + "99", color), "borderRadius": 8},
                        "label": {"show": True, "position": "right", "color": INK, "fontWeight": 600, "formatter": "{c}" + suffix}}])


def vbar(labels, values, colors, suffix="", decimals=1, rotate=0):
    data = [{"value": round(float(v), decimals) if decimals else int(v), "itemStyle": {"color": c}} for v, c in zip(values, colors)]
    return opt(legend={"show": False}, tooltip={"trigger": "item", "formatter": "{b}: {c}" + suffix},
               xAxis={**CAT, "data": lst(labels), "axisLabel": {"color": MUTE, "rotate": rotate, "interval": 0, "width": 92, "overflow": "break", "lineHeight": 15}}, yAxis=VAL,
               series=[{"type": "bar", "data": data, "barMaxWidth": 44, "itemStyle": {"borderRadius": [8, 8, 2, 2]},
                        "label": {"show": True, "position": "top", "color": INK, "fontWeight": 600, "formatter": "{c}" + suffix}}])


def heat(xs, ys, z, lo, hi):
    data = [[i, j, r1(z[j][i])] for j in range(len(ys)) for i in range(len(xs)) if r1(z[j][i]) is not None]
    return opt(grid={"left": 6, "right": 10, "top": 10, "bottom": 56, "containLabel": True}, legend={"show": False},
               tooltip={"trigger": "item", "formatter": "{@[2]}% fail"},
               xAxis={**CAT, "data": lst(xs), "axisLine": {"show": False}, "splitArea": {"show": False}},
               yAxis={**CAT, "data": lst(ys), "axisLine": {"show": False}},
               visualMap={"min": lo, "max": hi, "calculable": True, "orient": "horizontal", "left": "center", "bottom": 0, "itemHeight": 220, "itemWidth": 10,
                          "text": [f"{hi}% fail", f"{lo}%"], "textStyle": {"color": MUTE}, "inRange": {"color": ["#eef3ff", "#a9bcf5", "#4f6fe0", "#1e2f78"]}},
               series=[{"type": "heatmap", "data": data, "label": {"show": True, "color": INK, "fontSize": 11, "fontWeight": 500, "textBorderColor": "rgba(255,255,255,.85)", "textBorderWidth": 2},
                        "itemStyle": {"borderColor": "#fff", "borderWidth": 3, "borderRadius": 6},
                        "emphasis": {"itemStyle": {"shadowBlur": 10, "shadowColor": "rgba(15,23,42,.25)"}}}])


def ec(option, height=320, cls=""):
    js = json.dumps(option, separators=(",", ":"), default=lambda o: o.item() if hasattr(o, "item") else str(o)).replace("</", "<\\/")
    return f'<div class="ec {cls}" style="height:{height}px" data-o=\'{js.replace(chr(39), "&#39;")}\'></div>'


def card(option, title, note, wide=False, height=320, icon="chart"):
    return (f'<figure class="card{" wide" if wide else ""}"><h3><span class="ti">{ic(icon, 16)}</span>{title}</h3>'
            f'{ec(option, height)}<figcaption>{note}</figcaption></figure>')


def img_card(name, title, note, wide=False):
    """A chart saved by a notebook (docs/images), embedded in the page."""
    path = IMG / name
    if not path.exists():
        return ""
    data = base64.b64encode(path.read_bytes()).decode()
    return (f'<figure class="card{" wide" if wide else ""}"><h3><span class="ti">{ic("file", 16)}</span>{title}</h3>'
            f'<img alt="{title}" src="data:image/png;base64,{data}"><figcaption>{note}</figcaption></figure>')


def kpis(items):
    """items: dict(label, value, note, icon, pill=None, tone='', spark=None, spark_color=BLUE)."""
    out = []
    for it in items:
        pill = f'<em class="pill {it.get("tone", "")}">{it["pill"]}</em>' if it.get("pill") else ""
        spark = ""
        if it.get("spark") is not None:
            c = it.get("spark_color", BLUE)
            spark = ec({"grid": {"left": 0, "right": 0, "top": 4, "bottom": 0}, "xAxis": {"type": "category", "show": False, "boundaryGap": False},
                        "yAxis": {"type": "value", "show": False, "scale": True}, "tooltip": {"show": False},
                        "series": [{"type": "line", "data": [r1(v) for v in it["spark"]], "smooth": 0.4, "showSymbol": False,
                                    "lineStyle": {"width": 2, "color": c}, "areaStyle": {"color": grad(c + "33", c + "00")}}]}, 44, "spark")
        out.append(f'<div class="kpi"><span><i>{ic(it["icon"], 17)}</i>{it["label"]}</span><b>{it["value"]}</b>'
                   f'<small>{pill}{it["note"]}</small>{spark}</div>')
    return '<div class="kpis">' + "".join(out) + "</div>"


def grid(*cards, cls=""):
    return f'<div class="grid {cls}">' + "".join(cards) + "</div>"


def list_card(title, icon, rows, note):
    """A ranked list in a card: (label, sub, value, tone, bar 0-100)."""
    li = "".join(f'<li><span class="dot {t}">{ic("alert" if t == "bad" else "check", 15)}</span><div><b>{a}</b><small>{s}</small>'
                 f'<u><s class="{t}" style="width:{w:.0f}%"></s></u></div><strong class="{t}">{v}</strong></li>' for a, s, v, t, w in rows)
    return f'<figure class="card"><h3><span class="ti">{ic(icon, 16)}</span>{title}</h3><ul class="feed">{li}</ul><figcaption>{note}</figcaption></figure>'


pages = []          # (id, menu label, heading, one-line intro, html)
n = kpi["inspections"]
avg_fail = 100 * kpi.fails / n

# ------------------------------------------------------------------ 1. overview
monthly["label"] = monthly["year"].astype(str) + "-" + monthly["month"].astype(int).map("{:02d}".format)
f_year = bar_line(yearly["year"].astype(str), yearly["inspections"], yearly["fail_rate"], 30)
order_res = [r for r in ["Pass", "Conditional Pass", "Fail"] if r in set(results["result_group"])]
res_n = results.set_index("result_group")["n"]
f_mix = {"tooltip": {"trigger": "item", "formatter": "{b}: {c} ({d}%)"},
         "legend": {"bottom": 0, "icon": "circle", "itemWidth": 9, "itemHeight": 9, "textStyle": {"color": "#475569"}},
         "title": {"text": f"{100 * kpi.passes / n:.0f}%", "subtext": "passed", "left": "center", "top": "37%",
                   "textStyle": {"fontSize": 28, "fontWeight": 700, "color": INK}, "subtextStyle": {"color": MUTE, "fontSize": 13}},
         "series": [{"type": "pie", "radius": ["60%", "80%"], "center": ["50%", "46%"], "padAngle": 2, "itemStyle": {"borderRadius": 8},
                     "label": {"show": False}, "emphasis": {"scale": True, "scaleSize": 6},
                     "data": [{"name": r, "value": int(res_n[r]), "itemStyle": {"color": RES_COLORS[r]}} for r in order_res]}]}
fr0, fr1 = yearly["fail_rate"].iloc[0], yearly["fail_rate"].iloc[-1]
y0, y1 = int(yearly["year"].iloc[0]), int(yearly["year"].iloc[-1])
big_z = zips[zips["inspections"] >= 200]
watch = big_z.sort_values("fail_rate", ascending=False).head(5)
safe = big_z.sort_values("fail_rate").head(1).iloc[0]
mx_w = watch["fail_rate"].max()
mx_t = itype["fail_rate"].max()
pages.append(("overview", "Overview", "Overview", f"{n:,.0f} completed food inspections in Chicago, January 2022 to December 2025.",
              kpis([dict(label="Inspections", value=f"{n:,.0f}", note="completed, 2022-2025", icon="insp", spark=monthly["inspections"]),
                    dict(label="Pass rate", value=f"{100 * kpi.passes / n:.1f}%", note=f"{kpi.passes:,.0f} passes", icon="check"),
                    dict(label="Fail rate", value=f"{avg_fail:.1f}%", note=f"{y0} to {y1}", icon="x", pill=f"{fr1 - fr0:+.1f} pts",
                         tone="good" if fr1 < fr0 else "bad", spark=monthly["fail_rate"], spark_color=TEAL),
                    dict(label="Conditional pass", value=f"{100 * kpi.conditional / n:.1f}%", note=f"{kpi.conditional:,.0f} inspections", icon="alert"),
                    dict(label="Violations", value=f"{kpi.violations:,.0f}", note=f"{kpi.violations / n:.1f} per inspection", icon="list"),
                    dict(label="High-violation", value=f"{kpi.high_violation:,.0f}", note="inspections with 6+", icon="activity")])
              + grid(card(f_year, "Inspections and fail rate by year", "Bars = number of inspections, line = share that failed.", icon="chart"),
                     card(f_mix, "Result mix", "How the completed inspections ended.", icon="check"), cls="r21")
              + grid(list_card("ZIP codes to watch", "geo", [(f"ZIP {r.zip}", f"{r.inspections:,} inspections, {r.avg_violations:.1f} violations on average",
                                                              f"{r.fail_rate:.1f}%", "bad", 100 * r.fail_rate / mx_w) for r in watch.itertuples()],
                               f"Highest fail rate among ZIP codes with 200+ inspections. Safest: ZIP {safe.zip} at {safe.fail_rate:.1f}%."),
                     list_card("Fail rate by inspection type", "insp", [(r.grp, f"{r.inspections:,} inspections", f"{r.fail_rate:.1f}%",
                                                                        "bad" if r.fail_rate > avg_fail else "ok", 100 * r.fail_rate / mx_t) for r in itype.itertuples()],
                               "Red = fails more often than the overall average."))))

# ------------------------------------------------------------------ 2. facilities and risk
f_types = hbar(ftypes["facility_type"][::-1], ftypes["inspections"][::-1], BLUE, decimals=0)
fg = fgroups.sort_values("fail_rate")
f_groups = hbar(fg["facility_group"], fg["fail_rate"], BLUE2, "%", colors=[RED if v > avg_fail else "#7b95ec" for v in fg["fail_rate"]])
rk = risk.pivot(index="risk_group", columns="result_group", values="n").fillna(0)
rk = rk.loc[[r for r in ["High", "Medium", "Low", "Unknown"] if r in rk.index]]
f_risk = opt(xAxis={**CAT, "data": list(rk.index)}, yAxis={**VAL, "max": 100, "axisLabel": {"color": MUTE, "formatter": "{value}%"}},
             series=[{"name": c, "type": "bar", "stack": "a", "barMaxWidth": 56, "data": [r1(v) for v in 100 * rk[c] / rk.sum(axis=1)],
                      "itemStyle": {"color": RES_COLORS[c], "borderColor": "#fff", "borderWidth": 1.5,
                                    "borderRadius": [8, 8, 0, 0] if c == "Fail" else ([0, 0, 2, 2] if c == "Pass" else 0)},
                      "label": {"show": True, "color": "#fff", "fontWeight": 600, "formatter": "{c}%"}} for c in ["Pass", "Conditional Pass", "Fail"]])
order = ["None (0)", "Low (1-2)", "Medium (3-5)", "High (6-9)", "Very High (10+)", "Unknown"]
bands = bands.set_index("band").reindex(order).dropna().reset_index()
f_bands = vbar(bands["band"], bands["n"], ["#a9bcf5", "#7b95ec", BLUE2, ORANGE, RED, GREY][:len(bands)], decimals=0)
f_repeat = bar_line(repeat["inspection_number"], repeat["inspections"], repeat["fail_rate"])
pages.append(("facility", "Facilities & risk", "Facilities and risk", "Which kinds of places are inspected most, and which fail most.",
              grid(card(f_types, "Most inspected facility types", "Top 10 facility types by number of inspections.", icon="facility"),
                   card(f_groups, "Fail rate by facility group", f"Red bars fail more often than the overall average ({avg_fail:.1f}%)."),
                   card(f_risk, "Result by risk category", "Each bar adds up to 100% of that risk level's inspections.", icon="alert"),
                   card(f_bands, "Violations per inspection", "Unknown = a fail or conditional pass with no violation text.", icon="list"),
                   card(f_repeat, "Repeat inspections", "1st, 2nd, 3rd ... inspection of the same licensed facility, and how often each fails.", wide=True, icon="refresh"))))

# ------------------------------------------------------------------ 3. locations
f_area = bar_line(area["area"], area["inspections"], area["fail_rate"])
big = big_z.sort_values("fail_rate", ascending=False).head(12)[::-1]
f_zip = hbar(big["zip"], big["fail_rate"], RED, "%")
f_scatter = opt(legend={"show": False}, grid={"left": 6, "right": 20, "top": 30, "bottom": 50, "containLabel": True},
                tooltip={"trigger": "item", "formatter": "ZIP {@[2]}: {@[0]} inspections, {@[1]}% fail"},
                xAxis={**VAL, "name": "Inspections in the ZIP", "nameLocation": "middle", "nameGap": 28, "nameTextStyle": {"color": MUTE}},
                yAxis={**VAL, "name": "Fail rate %", "nameTextStyle": {"color": MUTE}, "scale": True},
                visualMap={"show": False, "dimension": 1, "min": float(big_z.fail_rate.min()), "max": float(big_z.fail_rate.max()),
                           "inRange": {"color": ["#a9bcf5", BLUE2, "#f59fb0", RED]}},
                series=[{"type": "scatter", "symbolSize": 14, "itemStyle": {"opacity": .85, "borderColor": "#fff", "borderWidth": 1.5},
                         "data": [[int(a), r1(b), str(z)] for a, b, z in zip(big_z.inspections, big_z.fail_rate, big_z.zip)],
                         "emphasis": {"scale": 1.5}}])
lo, hi = 10, 40
f_map = {"tooltip": {"trigger": "item", "formatter": "{@[2]} inspections, {@[3]}% fail"},
         "grid": {"left": 6, "right": 6, "top": 10, "bottom": 50, "containLabel": True},
         "xAxis": {**VAL, "scale": True, "name": "Longitude", "nameLocation": "middle", "nameGap": 26, "nameTextStyle": {"color": MUTE}},
         "yAxis": {**VAL, "scale": True, "name": "Latitude", "nameTextStyle": {"color": MUTE}},
         "visualMap": {"dimension": 3, "min": lo, "max": hi, "calculable": True, "orient": "horizontal", "left": "center", "bottom": 0,
                       "itemHeight": 260, "itemWidth": 10, "text": [f"{hi}% fail", f"{lo}%"], "textStyle": {"color": MUTE},
                       "inRange": {"color": ["#c7d4fb", "#4f6fe0", "#f59fb0", "#d61f45"]}},
         "series": [{"type": "scatter", "itemStyle": {"opacity": .8, "borderColor": "rgba(255,255,255,.7)", "borderWidth": .6},
                     "data": [{"value": [float(x), float(y), int(c), r1(r)], "symbolSize": round(min(c ** 0.5, 34) / 1.5 + 3, 1)}
                              for x, y, c, r in zip(cells.lon, cells.lat, cells.inspections, cells.fail_rate)]}]}
top_v = big_z.sort_values("avg_violations", ascending=False).head(10)[::-1]
f_viol = hbar(top_v["zip"], top_v["avg_violations"], ORANGE, "", 2)
pages.append(("geo", "Locations", "Locations", "Where inspections happen and where they fail most.",
              grid(card(f_area, "Inspections and fail rate by area", "Areas are quadrants of the Chicago street grid.", icon="geo"),
                   card(f_zip, "ZIP codes with the highest fail rate", "Only ZIP codes with at least 200 inspections.", icon="alert"),
                   card(f_scatter, "ZIP codes: volume vs fail rate", "Busy ZIP codes are not always the worst ones. Hover a dot for its ZIP."),
                   card(f_viol, "Most violations per inspection", "Average violations per inspection, top 10 ZIP codes.", icon="list"),
                   card(f_map, "Map of fail rate", "Each bubble is a small grid cell: size = inspections, colour = fail rate.", wide=True, height=620, icon="geo"))))

# ------------------------------------------------------------------ 4. inspections and violations
f_type_n = vbar(itype["grp"], itype["inspections"], [BLUE] * len(itype), decimals=0)
f_type_rate = vbar(itype["grp"], itype["fail_rate"], [RED if v > avg_fail else "#9fb1e6" for v in itype["fail_rate"]], "%")
f_month = bar_line(monthly["label"], monthly["inspections"], monthly["fail_rate"])
f_month["dataZoom"] = [{"type": "inside"}, {"type": "slider", "height": 18, "bottom": 30, "borderColor": "transparent", "backgroundColor": "#f1f4fa",
                                           "fillerColor": "rgba(39,71,168,.12)", "handleStyle": {"color": BLUE}, "textStyle": {"color": MUTE}}]
f_month["grid"]["bottom"] = 70
hm = monthly.pivot(index="year", columns="month", values="fail_rate")
months = [pd.Timestamp(2000, int(m), 1).strftime("%b") for m in hm.columns]
f_heat = heat(months, hm.index.astype(str).tolist(), hm.values.tolist(), 15, 30)
hf = heat_fg.assign(period=lambda d: d["year"].astype(str) + " Q" + d["quarter"].astype(str)).pivot(index="facility_group", columns="period", values="fail_rate")
f_heat2 = heat(list(hf.columns), list(hf.index), hf.values.tolist(), 15, 30)
pages.append(("insp", "Inspections", "Inspections and violations", "Why places are inspected, and how results change over time.",
              grid(card(f_type_n, "Inspections by type", "Canvass = routine visit, Complaint, License = new business, Re-inspection.", icon="insp"),
                   card(f_type_rate, "Fail rate by inspection type", "Red bars fail more often than average."),
                   card(f_month, "Monthly trend", "Inspections per month (bars) and the fail rate (line). Drag the slider to zoom.", wide=True, height=380, icon="activity"),
                   card(f_heat, "Fail rate by year and month", "Darker = more fails.", icon="clock"),
                   card(f_heat2, "Fail rate by facility group and quarter", "Darker = more fails.", icon="facility"))))

# ------------------------------------------------------------------ 5. data mining (results and charts of notebooks 07, 08, 09)
reg = pd.read_csv(RES / "regression_metrics.csv").set_index("Model")
dt = pd.read_csv(RES / "decision_tree_metrics.csv").set_index("Model")
rules = pd.read_csv(RES / "association_rules_selected.csv")
mlr, base_ = reg.loc["Multiple LR: all test inspections"], reg.loc["Baseline: predict the training mean"]
tree = dt.loc["Decision tree, validation-optimal threshold"]
reg_cmp = opt(legend={"show": False}, xAxis={**CAT, "data": [m.split(":")[0] for m in reg.index]}, yAxis=VAL,
              tooltip={"trigger": "item", "formatter": "{b}: MAE {c}"},
              series=[{"type": "bar", "barMaxWidth": 44, "data": [{"value": round(float(v), 2), "itemStyle": {"color": BLUE if "Multiple" in m else "#a9bcf5"}}
                                                                    for m, v in reg["MAE"].items()],
                       "itemStyle": {"borderRadius": [8, 8, 2, 2]}, "label": {"show": True, "position": "top", "color": INK, "fontWeight": 600}}])
rule_rows = "".join(f'<tr><td>{r.Rule}</td><td><span class="meter"><s style="width:{100 * r.confidence:.0f}%"></s></span>{r.confidence:.0%}</td>'
                    f'<td><b class="lift">{r.lift:.1f}&times;</b></td></tr>' for r in rules.head(8).itertuples())
pages.append(("mining", "Data mining", "Data mining", "Three models, trained on 2022-2024 and tested on 2025 (notebooks 07, 08 and 09).",
              "<h2>Regression: predict the number of violations</h2>"
              + kpis([dict(label="Model error (MAE)", value=f"{mlr.MAE:.2f}", note="violations, on 2025 data", icon="activity",
                           pill=f"{100 * (mlr.MAE - base_.MAE) / base_.MAE:+.0f}%", tone="good"),
                      dict(label="Simple guess error", value=f"{base_.MAE:.2f}", note="always predict the average", icon="list"),
                      dict(label="R²", value=f"{mlr.R2:.2f}", note="share of the variation explained", icon="chart")])
              + grid(card(reg_cmp, "Error of each model (MAE, lower is better)", "Every model is tested on 2025 inspections it never saw."),
                     img_card("nb_07_regression_1.png", "Regression charts", "From notebook 07."))
              + "<h2>Association rules: what goes together</h2>"
              + '<figure class="card wide"><h3><span class="ti">' + ic("list", 16) + '</span>Strongest rules</h3><div class="tw"><table><thead><tr><th>Rule (if &rArr; then)</th><th>Confidence</th><th>Lift</th></tr></thead>'
              + f"<tbody>{rule_rows}</tbody></table></div><figcaption>Confidence = how often the 'then' part is true when the 'if' part is. "
                "Lift above 1 = together more often than by chance.</figcaption></figure>"
              + grid(img_card("nb_08_association_mining_1.png", "Association charts (1)", "From notebook 08."), img_card("nb_08_association_mining_2.png", "Association charts (2)", "From notebook 08."))
              + "<h2>Decision tree: will this inspection fail?</h2>"
              + kpis([dict(label="ROC-AUC", value=f"{tree['ROC-AUC']:.3f}", note="0.5 = guessing, 1 = perfect", icon="activity"),
                      dict(label="Failures caught", value=f"{tree.Recall:.0%}", note=f"recall at cut-off {tree.threshold}", icon="check"),
                      dict(label="Precision", value=f"{tree.Precision:.0%}", note="of the flagged inspections really fail", icon="alert")])
              + grid(img_card("nb_09_decision_tree_2.png", "Decision tree charts (1)", "From notebook 09."), img_card("nb_09_decision_tree_3.png", "Decision tree charts (2)", "From notebook 09."),
                     img_card("nb_09_decision_tree_4.png", "Decision tree charts (3)", "From notebook 09.", wide=True))))

# ------------------------------------------------------------------ 6. the three warehouses
scal = pd.read_csv(RES / "distributed_scaling.csv")
stream = pd.read_csv(RES / "streaming_metrics.csv").set_index("metric")["value"]
same = int(scal["results_identical"].sum())


def wh(num, icon, title, text, foot):
    return (f'<div class="card wh"><div class="whn">{ic(icon, 20)}</div><small>Warehouse {num}</small><h4>{title}</h4>'
            f'<p>{text}</p><p class="mono">{foot}</p></div>')


pages.append(("dw", "Warehouses", "The three warehouses", "The same data stored three ways, as the brief asks.",
              '<div class="grid three">'
              + wh(1, "dw", "Batch warehouse", "PostgreSQL. A star schema (fact table in the middle, dimension tables around it), filled by the ETL: "
                   "January 2022 to November 2025 first, then December 2025 as an incremental load.", "pgAdmin · localhost:5432 · schema dw")
              + wh(2, "panel", "Distributed warehouse", f"Citus spreads PostgreSQL over 1 coordinator and 2 workers. The fact table is cut into 32 pieces (shards) "
                   f"by facility. {same} of {len(scal)} test queries gave the same answer as the single server.", "pgAdmin · localhost:5440")
              + wh(3, "activity", "Real-time warehouse", f"Past inspections are replayed as live events: Python &rarr; Kafka &rarr; Spark &rarr; ClickHouse &rarr; Grafana. "
                   f"{stream.iloc[0]:,.0f} events stored, {stream.iloc[1]:.0f} bad test events rejected.",
                   '<a href="http://localhost:3000/d/food-safety-rt">Grafana · localhost:3000</a>')
              + "</div>"
              + grid(img_card("citus_vs_centralized.png", "Single server vs Citus: query time", "On small data one server is faster; Citus pays off as the data grows."),
                     img_card("grafana_realtime_dashboard.png", "Real-time dashboard (Grafana)", "Replay simulation of past inspections, not live data."))))

# ------------------------------------------------------------------ the page
ECHARTS = (ROOT / "dashboard" / "vendor" / "echarts.min.js").read_text(encoding="utf-8").replace("</script", "<\\/script")
GROUPS = [("Analytics", ["overview", "facility", "geo", "insp"]), ("Models", ["mining"]), ("Platform", ["dw"])]
labels = {pid: label for pid, label, *_ in pages}
nav = "".join(f'<p class="grp">{g}</p>' + "".join(f'<a href="#{pid}" data-p="{pid}">{ic(pid)}<span>{labels[pid]}</span></a>' for pid in ids if pid in labels)
              for g, ids in GROUPS)
tabs = "".join(f'<a href="#{pid}" data-p="{pid}">{ic(pid, 15)}{label}</a>' for pid, label, *_ in pages)
secs = "".join(f'<section id="p-{pid}"><header><h1>{title}</h1><p>{intro}</p></header>{html}</section>' for pid, _, title, intro, html in pages)
labels_js = json.dumps(labels)
built = pd.Timestamp.now().strftime("%d %b %Y, %H:%M")
page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Food Safety Dashboard</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<script>if(window.self!==window.top)document.documentElement.classList.add('embed')</script>
<script>{ECHARTS}</script>
<style>
/* True blue theme (the presentation's blue). Blue menu on the left, white cards on a cool grey canvas; charts styled like MUI X Charts. */
:root{{--bg:#f3f5fa;--panel:#fff;--ink:#0f172a;--mute:#64748b;--line:#e4e9f2;--blue:#2747a8;--blue2:#4f6fe0;--soft:#eef2ff;--teal:#02b2af;
 --good:#059669;--good-soft:#e7f8f1;--bad:#e11d48;--bad-soft:#fff0f3;--r:16px;--sh:0 1px 2px rgba(15,23,42,.04),0 6px 20px -8px rgba(15,23,42,.08)}}
*{{box-sizing:border-box}}
body{{margin:0;font-family:Inter,system-ui,sans-serif;background:var(--bg);color:var(--ink);-webkit-font-smoothing:antialiased;font-size:14px}}
.ic{{flex:none;vertical-align:middle}}
.app{{display:grid;grid-template-columns:252px minmax(0,1fr);min-height:100vh}}
aside{{position:sticky;top:0;height:100vh;display:flex;flex-direction:column;padding:18px 14px;overflow-y:auto;color:#dbe4ff;
 background:radial-gradient(120% 60% at 0% 0%,#3557c9 0%,transparent 60%),linear-gradient(180deg,#22409a 0%,#1a2f73 100%)}}
.brand{{display:flex;align-items:center;gap:11px;padding:2px 8px 18px}}
.logo{{width:38px;height:38px;border-radius:11px;background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.22);color:#fff;display:grid;place-items:center}}
.brand small{{display:block;color:#a9b9ef;font-size:11.5px}} .brand b{{font-size:15.5px;font-weight:700;color:#fff}}
.find{{display:flex;align-items:center;gap:8px;background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.16);border-radius:11px;padding:9px 11px;color:#c3cff7;margin-bottom:4px}}
.find input{{border:0;outline:0;font:inherit;width:100%;background:none;color:#fff}} .find input::placeholder{{color:#a9b9ef}}
.grp{{margin:18px 10px 6px;font-size:10.5px;font-weight:600;letter-spacing:.09em;text-transform:uppercase;color:#8ea2e6}}
aside nav a{{display:flex;align-items:center;gap:11px;padding:10px 11px;border-radius:11px;color:#dbe4ff;text-decoration:none;font-weight:500;margin-bottom:2px;transition:background .15s}}
aside nav a:hover{{background:rgba(255,255,255,.08)}} aside nav a.on{{background:#fff;color:var(--blue);box-shadow:0 6px 16px -6px rgba(0,0,0,.35)}}
.foot{{margin-top:auto;padding:14px 10px 2px;border-top:1px solid rgba(255,255,255,.14);font-size:12px;color:#a9b9ef;line-height:1.65}} .foot b{{color:#fff;font-weight:600}}
.panel{{min-width:0}}
.bar{{display:flex;align-items:center;gap:16px;padding:14px 28px;font-size:13px;color:var(--mute);position:sticky;top:0;z-index:4;
 background:rgba(243,245,250,.85);backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}}
.bar .crumb{{display:flex;align-items:center;gap:7px;color:var(--ink);font-weight:500}} .bar .crumb em{{font-style:normal;color:var(--mute)}} .bar .sp{{margin-left:auto}}
.bar .chip{{display:flex;align-items:center;gap:6px;padding:6px 11px;border-radius:999px;background:#fff;border:1px solid var(--line)}}
.bar .live{{width:7px;height:7px;border-radius:50%;background:#10b981;box-shadow:0 0 0 3px rgba(16,185,129,.18)}}
.bar a.chip{{color:#fff;background:var(--blue);border-color:var(--blue);font-weight:500;text-decoration:none}}
.tabs{{display:none}}
main{{padding:26px 28px 48px;max-width:1500px}}
section{{display:none}} section.on{{display:block;animation:in .35s cubic-bezier(.2,.7,.2,1)}} @keyframes in{{from{{opacity:0;transform:translateY(6px)}}}}
section header{{margin:0 0 20px}} section header h1{{font-size:24px;font-weight:700;margin:0 0 4px;letter-spacing:-.02em}} section header p{{color:var(--mute);margin:0}}
h2{{font-size:15px;font-weight:600;margin:30px 0 12px;display:flex;align-items:center;gap:10px}} h2:after{{content:"";flex:1;height:1px;background:var(--line)}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:14px;margin-bottom:16px}}
.kpi{{position:relative;background:var(--panel);border:1px solid var(--line);border-radius:var(--r);padding:16px 18px 14px;box-shadow:var(--sh);overflow:hidden;transition:transform .15s,box-shadow .15s}}
.kpi:hover{{transform:translateY(-2px);box-shadow:0 12px 28px -12px rgba(39,71,168,.3)}}
.kpi span{{display:flex;align-items:center;gap:9px;color:var(--mute);font-size:12.5px;font-weight:500}}
.kpi span i{{width:30px;height:30px;border-radius:9px;background:var(--soft);color:var(--blue);display:grid;place-items:center}}
.kpi b{{display:block;font-size:28px;font-weight:700;letter-spacing:-.025em;margin:12px 0 6px;font-variant-numeric:tabular-nums}}
.kpi small{{display:flex;align-items:center;gap:6px;color:var(--mute);font-size:12px}}
.kpi .spark{{margin:8px -18px -14px}}
.pill{{white-space:nowrap;font-style:normal;font-weight:600;font-size:11.5px;padding:2px 8px;border-radius:999px;background:var(--soft);color:var(--blue)}}
.pill.good{{background:var(--good-soft);color:var(--good)}} .pill.bad{{background:var(--bad-soft);color:var(--bad)}}
.grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin-bottom:16px}} .grid.r21{{grid-template-columns:minmax(0,2fr) minmax(0,1fr)}} .grid.three{{grid-template-columns:repeat(3,minmax(0,1fr))}}
.card{{background:var(--panel);border:1px solid var(--line);border-radius:var(--r);margin:0;min-width:0;padding:16px 18px 14px;box-shadow:var(--sh)}} .card.wide{{grid-column:1/-1}}
.card h3{{display:flex;align-items:center;gap:10px;font-size:14.5px;font-weight:600;color:var(--ink);margin:0 0 10px;letter-spacing:-.005em}}
.ti{{width:28px;height:28px;border-radius:8px;background:var(--soft);color:var(--blue);display:grid;place-items:center;flex:none}}
.card img{{display:block;width:100%;height:auto;border-radius:10px;border:1px solid var(--line)}} figcaption{{color:var(--mute);font-size:12px;margin-top:8px}}
.feed{{list-style:none;margin:0;padding:0}} .feed li{{display:flex;align-items:center;gap:12px;padding:11px 0;border-bottom:1px solid #eef1f6}} .feed li:last-child{{border:0}}
.feed div{{min-width:0;flex:1}} .feed b{{display:block;font-weight:500;font-size:13.5px}} .feed small{{color:var(--mute);font-size:12px}}
.feed u{{display:block;height:5px;border-radius:9px;background:#eef1f6;margin-top:7px;overflow:hidden}} .feed s{{display:block;height:100%;border-radius:9px;background:var(--blue2)}} .feed s.bad{{background:linear-gradient(90deg,#f59fb0,var(--bad))}}
.feed strong{{font-weight:700;font-variant-numeric:tabular-nums;font-size:14px}} .feed strong.bad{{color:var(--bad)}} .feed strong.ok{{color:var(--good)}}
.dot{{width:32px;height:32px;border-radius:10px;display:grid;place-items:center;flex:none}} .dot.bad{{background:var(--bad-soft);color:var(--bad)}} .dot.ok{{background:var(--good-soft);color:var(--good)}}
.wh small{{color:var(--mute);font-size:11.5px;font-weight:600;text-transform:uppercase;letter-spacing:.06em}} .wh h4{{margin:2px 0 8px;font-size:16px}}
.wh p{{font-size:13px;color:#334155;line-height:1.6;margin:0 0 8px}}
.whn{{width:42px;height:42px;border-radius:12px;background:linear-gradient(135deg,var(--blue2),var(--blue));color:#fff;display:grid;place-items:center;margin-bottom:12px;box-shadow:0 8px 18px -8px rgba(39,71,168,.7)}}
.mono{{font-family:ui-monospace,Consolas,monospace;font-size:12px!important;color:var(--mute)!important}} a{{color:var(--blue)}}
.tw{{overflow-x:auto}} table{{border-collapse:collapse;width:100%;font-size:13px}} th,td{{text-align:left;padding:11px 12px;border-bottom:1px solid #eef1f6}}
th{{color:var(--mute);font-weight:500;font-size:12px;background:#f8fafd}} tr:hover td{{background:#fafbff}}
.meter{{display:inline-block;width:90px;height:6px;border-radius:9px;background:#eef1f6;margin-right:10px;vertical-align:middle;overflow:hidden}} .meter s{{display:block;height:100%;background:var(--blue2);border-radius:9px}}
.lift{{display:inline-block;padding:2px 8px;border-radius:999px;background:var(--soft);color:var(--blue);font-weight:600}}
/* inside the Project Hub (it has its own menu): no second sidebar, page tabs instead */
.embed .app{{grid-template-columns:1fr}} .embed aside,.embed .bar{{display:none}}
.embed .tabs,.tabs.m{{display:flex;gap:6px;padding:10px 24px;border-bottom:1px solid var(--line);overflow-x:auto;background:#fff}}
.tabs a{{display:flex;align-items:center;gap:7px;padding:7px 13px;border-radius:999px;color:#475569;text-decoration:none;font-weight:500;white-space:nowrap;font-size:13px;border:1px solid transparent}}
.tabs a:hover{{background:var(--bg)}} .tabs a.on{{background:var(--blue);color:#fff}}
@media (max-width:980px){{.app{{grid-template-columns:1fr}} aside{{display:none}} .tabs{{display:flex;gap:6px;padding:10px 16px;border-bottom:1px solid var(--line);overflow-x:auto;background:#fff}}
 main{{padding:16px}} .bar{{padding:12px 16px}} .grid,.grid.r21,.grid.three{{grid-template-columns:1fr}} .bar .hide{{display:none}}}}
</style></head><body>
<div class="app">
<aside>
 <div class="brand"><div class="logo">{ic("leaf", 20)}</div><div><small>Chicago, 2022-2025</small><b>Food Safety</b></div></div>
 <label class="find">{ic("search", 16)}<input id="q" placeholder="Jump to a page" autocomplete="off"></label>
 <nav>{nav}</nav>
 <div class="foot"><b>Exploratory Data Analytics (PEC)</b><br>Data: PostgreSQL warehouse (dw)<br>Aryan, Omkar, Vishwaraj, Rushikesh</div>
</aside>
<div class="panel">
 <div class="bar"><span class="crumb">{ic("home", 15)}<em>Dashboard /</em><span id="crumb">Overview</span></span><span class="sp"></span>
  <span class="chip hide"><span class="live"></span>Warehouse data</span><span class="chip hide">{ic("clock", 15)}Built {built}</span>
  <a class="chip" href="javascript:location.reload()">{ic("refresh", 15)}Reload</a></div>
 <nav class="tabs">{tabs}</nav>
 <main>{secs}</main>
</div></div>
<script>
const labels={labels_js};
const TIP={{backgroundColor:'rgba(255,255,255,.98)',borderColor:'#e4e9f2',borderWidth:1,padding:[10,14],textStyle:{{color:'#0f172a',fontSize:12.5}},
 extraCssText:'box-shadow:0 12px 32px -8px rgba(15,23,42,.22);border-radius:12px;'}};
function draw(el){{const o=JSON.parse(el.dataset.o);if(o.tooltip&&o.tooltip.show!==false)o.tooltip=Object.assign({{}},TIP,o.tooltip);
 o.textStyle={{fontFamily:'Inter, system-ui, sans-serif'}};o.animationDuration=900;o.animationEasing='cubicOut';
 el._c=echarts.init(el,null,{{renderer:'svg'}});el._c.setOption(o);}}
function charts(sec){{sec.querySelectorAll('.ec').forEach(el=>el._c?el._c.resize():draw(el));}}
function show(p){{if(!document.getElementById('p-'+p))p='overview';document.querySelectorAll('section').forEach(s=>s.classList.toggle('on',s.id==='p-'+p));
 document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('on',a.dataset.p===p));document.getElementById('crumb').textContent=labels[p];
 requestAnimationFrame(()=>charts(document.getElementById('p-'+p)));window.scrollTo(0,0);}}
window.addEventListener('hashchange',()=>show(location.hash.slice(1)));show(location.hash.slice(1));
let t;window.addEventListener('resize',()=>{{clearTimeout(t);t=setTimeout(()=>charts(document.querySelector('section.on')),120);}});
const q=document.getElementById('q');
q.addEventListener('input',e=>{{const v=e.target.value.toLowerCase();document.querySelectorAll('aside nav a').forEach(a=>a.style.display=a.textContent.toLowerCase().includes(v)?'':'none');}});
q.addEventListener('keydown',e=>{{if(e.key==='Enter'){{const a=[...document.querySelectorAll('aside nav a')].find(a=>a.style.display!=='none');if(a)location.hash=a.dataset.p;}}}});
</script></body></html>"""
out = ROOT / "dashboard" / "food_safety_dashboard.html"
out.write_text(page, encoding="utf-8")
print("written", out.relative_to(ROOT), f"{out.stat().st_size / 1e6:.1f} MB")
