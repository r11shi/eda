"""Part F - the project dashboard: one self-contained HTML page (open it by double-clicking, no server needed).

The charts read the PostgreSQL warehouse (schema dw). Pages: Overview, Facilities and risk, Locations, Inspections and violations
(the four sections the brief asks for), Data mining (regression, association rules, decision tree) and The three warehouses.

    python dashboard/build_dashboard.py       ->  dashboard/food_safety_dashboard.html
"""
import base64
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
from plotly.offline import get_plotlyjs
from plotly.subplots import make_subplots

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


# one palette: orange = brand / volume, green / amber / red = pass / conditional / fail, warm greys for the rest
GREEN, ORANGE, RED, BLUE, GREY = "#12b76a", "#f79009", "#f04438", "#ff6a1a", "#d6d3d1"
INK = "#1c1917"
RES_COLORS = {"Pass": GREEN, "Conditional Pass": ORANGE, "Fail": RED}
pio.templates["food"] = go.layout.Template(layout=dict(
    font=dict(family="Inter, system-ui, sans-serif", size=12, color="#57534e"), colorway=[BLUE, INK, GREEN, ORANGE, RED, "#a8a29e"],
    xaxis=dict(showgrid=False, linecolor="#e7e5e4", ticks="", zeroline=False), yaxis=dict(gridcolor="#f0efed", griddash="dot", zeroline=False, linecolor="rgba(0,0,0,0)"),
    hoverlabel=dict(bgcolor="#fff", bordercolor="#e7e5e4", font=dict(color=INK, family="Inter")), bargap=0.35))
BASE = dict(template="plotly_white+food", font=dict(family="Inter, system-ui, sans-serif", size=12, color="#57534e"), margin=dict(l=50, r=20, t=16, b=45),
            height=340, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", legend=dict(orientation="h", y=-0.18))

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


# ------------------------------------------------------------------ small helpers for the page
def fig_html(fig, height=None):
    if height:
        fig.update_layout(height=height)
    return pio.to_html(fig, full_html=False, include_plotlyjs=False, config={"displayModeBar": False, "responsive": True})


def bar(x, y, color=BLUE, orient="v", text=None, fmt=None):
    f = go.Figure(go.Bar(x=x if orient == "v" else y, y=y if orient == "v" else x, orientation=orient, marker_color=color, text=text, texttemplate=fmt, textposition="outside"))
    f.update_layout(**BASE)
    f.update_yaxes(type="category") if orient == "h" else f.update_xaxes(type="category")
    return f


def bars_and_rate(x, counts, rate, rate_max=35):
    """Bars = number of inspections (left axis), line = fail rate % (right axis)."""
    f = make_subplots(specs=[[{"secondary_y": True}]])
    f.add_bar(x=x, y=counts, name="Inspections", marker=dict(color="#fdc9a6", cornerradius=4), secondary_y=False)
    f.add_scatter(x=x, y=rate, name="Fail rate %", mode="lines+markers", line=dict(color=INK, width=2.5, shape="spline"),
                  marker=dict(size=7, color="#fff", line=dict(color=BLUE, width=2.5)), secondary_y=True)
    f.update_layout(**BASE); f.update_yaxes(title_text="Fail rate %", range=[0, rate_max], dtick=5, showgrid=False, secondary_y=True)
    return f


def card(fig, title, note, wide=False, height=None):
    """One chart on a white card: a title, the chart, and one line saying what it shows."""
    return (f'<figure class="card{" wide" if wide else ""}"><h3>{ic("chart", 16)}{title}<i>{ic("more", 16)}</i></h3>'
            f'<div class="body">{fig_html(fig, height)}<figcaption>{note}</figcaption></div></figure>')


def img_card(name, title, note, wide=False):
    """A chart saved by a notebook (docs/images), embedded in the page."""
    path = IMG / name
    if not path.exists():
        return ""
    data = base64.b64encode(path.read_bytes()).decode()
    return (f'<figure class="card{" wide" if wide else ""}"><h3>{ic("file", 16)}{title}<i>{ic("more", 16)}</i></h3>'
            f'<div class="body"><img alt="{title}" src="data:image/png;base64,{data}"><figcaption>{note}</figcaption></div></figure>')


KPI_ICONS = ["insp", "check", "x", "alert", "list", "activity"]


def kpis(items):
    """items: (label, value, note) or (label, value, note, icon, pill, pill_tone)."""
    out = []
    for i, it in enumerate(items):
        a, b, c = it[:3]
        icon = it[3] if len(it) > 3 else KPI_ICONS[i % len(KPI_ICONS)]
        pill = f'<em class="pill {it[5] if len(it) > 5 else ""}">{it[4]}</em>' if len(it) > 4 else ""
        out.append(f'<div class="kpi"><span>{ic(icon, 16)}{a}</span><b>{b}</b><small>{pill}{c}</small></div>')
    return '<div class="kpis">' + "".join(out) + "</div>"


def grid(*cards, cls=""):
    return f'<div class="grid {cls}">' + "".join(cards) + "</div>"


def list_card(title, icon, rows, note):
    """A ranked list in a card, like an activity feed: (label, sub, value, tone)."""
    li = "".join(f'<li><span class="dot {t}">{ic("alert" if t == "bad" else "check", 15)}</span><div><b>{a}</b><small>{s}</small></div><strong class="{t}">{v}</strong></li>'
                 for a, s, v, t in rows)
    return f'<figure class="card"><h3>{ic(icon, 16)}{title}<i>{ic("more", 16)}</i></h3><div class="body"><ul class="feed">{li}</ul><figcaption>{note}</figcaption></div></figure>'


pages = []          # (id, menu label, heading, one-line intro, html)

# ------------------------------------------------------------------ 1. overview
n = kpi["inspections"]
f_year = bars_and_rate(yearly["year"].astype(str), yearly["inspections"], yearly["fail_rate"], 30)
f_mix = go.Figure(go.Pie(labels=results["result_group"], values=results["n"], hole=0.72, marker=dict(colors=[RES_COLORS[r] for r in results["result_group"]], line=dict(color="#fff", width=3)),
                         sort=False, textinfo="none"))
f_mix.update_layout(**BASE); f_mix.update_layout(margin=dict(l=10, r=10, t=10, b=40),
                                                  annotations=[dict(text=f"<b style='font-size:22px;color:{INK}'>{100 * kpi.passes / n:.0f}%</b><br>passed", showarrow=False)])
fr0, fr1 = yearly["fail_rate"].iloc[0], yearly["fail_rate"].iloc[-1]
y0, y1 = int(yearly["year"].iloc[0]), int(yearly["year"].iloc[-1])
watch = zips[zips["inspections"] >= 200].sort_values("fail_rate", ascending=False).head(5)
safe = zips[zips["inspections"] >= 200].sort_values("fail_rate").head(1).iloc[0]
pages.append(("overview", "Overview", "Overview", f"{n:,.0f} completed food inspections in Chicago, January 2022 to December 2025.",
              kpis([("Inspections", f"{n:,.0f}", "completed, 2022-2025", "insp"),
                    ("Pass rate", f"{100 * kpi.passes / n:.1f}%", f"{kpi.passes:,.0f} passes", "check"),
                    ("Fail rate", f"{100 * kpi.fails / n:.1f}%", f"{y0} → {y1}", "x", f"{fr1 - fr0:+.1f} pts", "good" if fr1 < fr0 else "bad"),
                    ("Conditional pass", f"{100 * kpi.conditional / n:.1f}%", f"{kpi.conditional:,.0f} inspections", "alert"),
                    ("Violations", f"{kpi.violations:,.0f}", f"{kpi.violations / n:.1f} per inspection", "list"),
                    ("High-violation", f"{kpi.high_violation:,.0f}", "inspections with 6+", "activity")])
              + grid(card(f_year, "Inspections and fail rate by year", "Bars = number of inspections, line = share that failed."),
                     card(f_mix, "Result mix", "How the completed inspections ended."), cls="r21")
              + grid(list_card("ZIP codes to watch", "geo", [(f"ZIP {r.zip}", f"{r.inspections:,} inspections · {r.avg_violations:.1f} violations avg", f"{r.fail_rate:.1f}%", "bad")
                                                             for r in watch.itertuples()],
                               f"Highest fail rate among ZIP codes with 200+ inspections. Safest: ZIP {safe.zip} at {safe.fail_rate:.1f}%."),
                     list_card("Fail rate by inspection type", "insp", [(r.grp, f"{r.inspections:,} inspections", f"{r.fail_rate:.1f}%", "bad" if r.fail_rate > 100 * kpi.fails / n else "ok")
                                                                        for r in itype.itertuples()],
                               "Red = fails more often than the overall average."))))

# ------------------------------------------------------------------ 2. facilities and risk
f_types = bar(ftypes["facility_type"][::-1], ftypes["inspections"][::-1], BLUE, "h", ftypes["inspections"][::-1], "%{text:,}")
f_types.update_layout(margin=dict(l=190, r=40)); f_types.update_xaxes(range=[0, 50000])
f_groups = go.Figure(go.Bar(x=fgroups["facility_group"], y=fgroups["fail_rate"], marker_color=[RED if v > 23.3 else GREY for v in fgroups["fail_rate"]],
                            text=fgroups["fail_rate"].round(1), textposition="outside"))
f_groups.update_layout(**BASE); f_groups.update_xaxes(tickangle=-20); f_groups.update_layout(margin=dict(b=110))
rk = risk.pivot(index="risk_group", columns="result_group", values="n").fillna(0)
rk = rk.loc[[r for r in ["High", "Medium", "Low", "Unknown"] if r in rk.index]]
f_risk = go.Figure([go.Bar(name=c, x=rk.index, y=100 * rk[c] / rk.sum(axis=1), marker_color=RES_COLORS[c], text=(100 * rk[c] / rk.sum(axis=1)).round(1),
                           textposition="inside") for c in ["Pass", "Conditional Pass", "Fail"]])
f_risk.update_layout(barmode="stack", yaxis_title="% of inspections", **BASE)
order = ["None (0)", "Low (1-2)", "Medium (3-5)", "High (6-9)", "Very High (10+)", "Unknown"]
bands = bands.set_index("band").reindex(order).dropna().reset_index()
f_bands = go.Figure(go.Bar(x=bands["band"], y=bands["n"], marker_color=[GREEN, "#8fc9a8", ORANGE, RED, "#8b1a1a", GREY][:len(bands)], text=bands["n"],
                           texttemplate="%{text:,}", textposition="outside"))
f_bands.update_layout(**BASE)
f_repeat = bars_and_rate(repeat["inspection_number"], repeat["inspections"], repeat["fail_rate"])
pages.append(("facility", "Facilities & risk", "Facilities and risk", "Which kinds of places are inspected most, and which fail most.",
              grid(card(f_types, "Most inspected facility types", "Top 10 facility types by number of inspections."),
                   card(f_groups, "Fail rate by facility group", "Red bars fail more often than the overall average (about 23%)."),
                   card(f_risk, "Result by risk category", "Each bar adds up to 100% of that risk level's inspections."),
                   card(f_bands, "Violations per inspection", "Unknown = a fail or conditional pass with no violation text."),
                   card(f_repeat, "Repeat inspections", "1st, 2nd, 3rd ... inspection of the same licensed facility, and how often each fails.", wide=True))))

# ------------------------------------------------------------------ 3. locations
f_area = bars_and_rate(area["area"], area["inspections"], area["fail_rate"])
big = zips[zips["inspections"] >= 200].sort_values("fail_rate", ascending=False).head(12)[::-1]
f_zip = bar(big["zip"], big["fail_rate"], "#f97066", "h", big["fail_rate"].round(1), "%{text}%"); f_zip.update_xaxes(title="Fail rate %")
sc = zips[zips["inspections"] >= 200]
f_scatter = go.Figure(go.Scatter(x=sc["inspections"], y=sc["fail_rate"], mode="markers+text", text=sc["zip"], textposition="top center", textfont=dict(size=8),
                                 marker=dict(size=10, color=sc["fail_rate"], colorscale="YlOrRd", showscale=True, colorbar=dict(title="Fail %"))))
f_scatter.update_layout(xaxis_title="Inspections in the ZIP", yaxis_title="Fail rate %", **BASE)
f_map = go.Figure(go.Scatter(x=cells["lon"], y=cells["lat"], mode="markers",
                             marker=dict(size=(cells["inspections"] ** 0.5).clip(upper=34) / 1.6 + 3, color=cells["fail_rate"], colorscale="YlOrRd", cmin=10, cmax=40,
                                         showscale=True, colorbar=dict(title="Fail %"), line=dict(width=0.5, color="#555")),
                             text=[f"{a:,} inspections, {r:.1f}% fail" for a, r in zip(cells.inspections, cells.fail_rate)], hoverinfo="text"))
f_map.update_layout(xaxis_title="Longitude", yaxis_title="Latitude", **BASE); f_map.update_yaxes(scaleanchor="x", scaleratio=1.35)
top_v = zips[zips["inspections"] >= 200].sort_values("avg_violations", ascending=False).head(10)[::-1]
f_viol = bar(top_v["zip"], top_v["avg_violations"], "#fdb022", "h", top_v["avg_violations"].round(2), "%{text}")
pages.append(("geo", "Locations", "Locations", "Where inspections happen and where they fail most.",
              grid(card(f_area, "Inspections and fail rate by area", "Areas are quadrants of the Chicago street grid."),
                   card(f_zip, "ZIP codes with the highest fail rate", "Only ZIP codes with at least 200 inspections."),
                   card(f_scatter, "ZIP codes: volume vs fail rate", "Busy ZIP codes are not always the worst ones."),
                   card(f_viol, "Most violations per inspection", "Average violations per inspection, top 10 ZIP codes."),
                   card(f_map, "Map of fail rate", "Each bubble is a small grid cell: size = inspections, colour = fail rate.", wide=True, height=600))))

# ------------------------------------------------------------------ 4. inspections and violations
f_type_rate = go.Figure(go.Bar(x=itype["grp"], y=itype["fail_rate"], marker_color=[RED if v > 23.3 else GREY for v in itype["fail_rate"]],
                               text=itype["fail_rate"].round(1), textposition="outside"))
f_type_rate.update_layout(**BASE)
f_type_n = go.Figure(go.Bar(x=itype["grp"], y=itype["inspections"], marker_color=BLUE, text=itype["inspections"], texttemplate="%{text:,}", textposition="outside"))
f_type_n.update_layout(**BASE)
monthly["period"] = pd.to_datetime(dict(year=monthly.year, month=monthly.month, day=1))
f_month = bars_and_rate(monthly["period"], monthly["inspections"], monthly["fail_rate"])
hm = monthly.pivot(index="year", columns="month", values="fail_rate")
f_heat = go.Figure(go.Heatmap(z=hm.values, x=[pd.Timestamp(2000, m, 1).strftime("%b") for m in hm.columns], y=hm.index.astype(str), colorscale="YlOrRd",
                              text=hm.round(1).values, texttemplate="%{text}", colorbar=dict(title="Fail %")))
f_heat.update_layout(**BASE)
hf = heat_fg.assign(period=lambda d: d["year"].astype(str) + " Q" + d["quarter"].astype(str)).pivot(index="facility_group", columns="period", values="fail_rate")
f_heat2 = go.Figure(go.Heatmap(z=hf.values, x=hf.columns, y=hf.index, colorscale="YlOrRd", text=hf.round(1).values, texttemplate="%{text}", colorbar=dict(title="Fail %")))
f_heat2.update_layout(**BASE); f_heat2.update_layout(margin=dict(l=190, b=60))
pages.append(("insp", "Inspections", "Inspections and violations", "Why places are inspected, and how results change over time.",
              grid(card(f_type_n, "Inspections by type", "Canvass = routine visit, Complaint, License = new business, Re-inspection."),
                   card(f_type_rate, "Fail rate by inspection type", "Red bars fail more often than average."),
                   card(f_month, "Monthly trend", "Inspections per month (bars) and the fail rate (line).", wide=True),
                   card(f_heat, "Fail rate by year and month", "Darker = more fails."),
                   card(f_heat2, "Fail rate by facility group and quarter", "Darker = more fails."))))

# ------------------------------------------------------------------ 5. data mining (results and charts of notebooks 07, 08, 09)
reg = pd.read_csv(RES / "regression_metrics.csv").set_index("Model")
dt = pd.read_csv(RES / "decision_tree_metrics.csv").set_index("Model")
rules = pd.read_csv(RES / "association_rules_selected.csv")
mlr, base_ = reg.loc["Multiple LR: all test inspections"], reg.loc["Baseline: predict the training mean"]
tree = dt.loc["Decision tree, validation-optimal threshold"]
rule_rows = "".join(f"<tr><td>{r.Rule}</td><td>{r.confidence:.0%}</td><td>{r.lift:.1f}</td></tr>" for r in rules.head(8).itertuples())
pages.append(("mining", "Data mining", "Data mining", "Three models, trained on 2022-2024 and tested on 2025 (notebooks 07, 08 and 09).",
              "<h2>Regression: predict the number of violations</h2>"
              + kpis([("Model error (MAE)", f"{mlr.MAE:.2f}", "violations, on 2025 data"), ("Simple guess error", f"{base_.MAE:.2f}", "always predict the average"),
                      ("R²", f"{mlr.R2:.2f}", "share of the variation explained")])
              + grid(img_card("nb_07_regression_1.png", "Regression charts (1)", "From notebook 07."), img_card("nb_07_regression_2.png", "Regression charts (2)", "From notebook 07."))
              + "<h2>Association rules: what goes together</h2>"
              + '<figure class="card wide"><h3>Strongest rules</h3><div class="tw"><table><thead><tr><th>Rule (if &rArr; then)</th><th>Confidence</th><th>Lift</th></tr></thead>'
              + f"<tbody>{rule_rows}</tbody></table></div><figcaption>Confidence = how often the 'then' part is true when the 'if' part is. "
                "Lift above 1 = together more often than by chance.</figcaption></figure>"
              + grid(img_card("nb_08_association_mining_1.png", "Association charts (1)", "From notebook 08."), img_card("nb_08_association_mining_2.png", "Association charts (2)", "From notebook 08."))
              + "<h2>Decision tree: will this inspection fail?</h2>"
              + kpis([("AUC", f"{tree['ROC-AUC']:.3f}", "0.5 = guessing, 1 = perfect"), ("Failures caught", f"{tree.Recall:.0%}", f"recall at cut-off {tree.threshold}"),
                      ("Precision", f"{tree.Precision:.0%}", "of the flagged inspections really fail")])
              + grid(img_card("nb_09_decision_tree_2.png", "Decision tree charts (1)", "From notebook 09."), img_card("nb_09_decision_tree_3.png", "Decision tree charts (2)", "From notebook 09."),
                     img_card("nb_09_decision_tree_4.png", "Decision tree charts (3)", "From notebook 09.", wide=True))))

# ------------------------------------------------------------------ 6. the three warehouses
scal = pd.read_csv(RES / "distributed_scaling.csv")
stream = pd.read_csv(RES / "streaming_metrics.csv").set_index("metric")["value"]
same = int(scal["results_identical"].sum())
pages.append(("dw", "Warehouses", "The three warehouses", "The same data stored three ways, as the brief asks.",
              '<div class="grid three">'
              '<div class="card"><h3>1 · Batch warehouse</h3><p>PostgreSQL. A star schema (fact table in the middle, dimension tables around it), filled by the ETL: '
              'January 2022 to November 2025 first, then December 2025 as an incremental load.</p><p class="mono">pgAdmin · localhost:5432 · schema dw</p></div>'
              f'<div class="card"><h3>2 · Distributed warehouse</h3><p>Citus spreads PostgreSQL over 1 coordinator and 2 workers. The fact table is cut into 32 pieces (shards) '
              f'by facility. {same} of {len(scal)} test queries gave the same answer as the single server.</p><p class="mono">pgAdmin · localhost:5440</p></div>'
              f'<div class="card"><h3>3 · Real-time warehouse</h3><p>Past inspections are replayed as live events: Python &rarr; Kafka &rarr; Spark &rarr; ClickHouse &rarr; Grafana. '
              f'{stream.iloc[0]:,.0f} events stored, {stream.iloc[1]:.0f} bad test events rejected.</p><p class="mono"><a href="http://localhost:3000/d/food-safety-rt">Grafana · localhost:3000</a></p></div></div>'
              + grid(img_card("citus_vs_centralized.png", "Single server vs Citus: query time", "On small data one server is faster; Citus pays off as the data grows."),
                     img_card("grafana_realtime_dashboard.png", "Real-time dashboard (Grafana)", "Replay simulation of past inspections, not live data."))))

# ------------------------------------------------------------------ the page
GROUPS = [("Analytics", ["overview", "facility", "geo", "insp"]), ("Models", ["mining"]), ("Platform", ["dw"])]
labels = {pid: label for pid, label, *_ in pages}
nav = "".join(f'<p class="grp">{g}</p>' + "".join(f'<a href="#{pid}" data-p="{pid}">{ic(pid)}<span>{labels[pid]}</span></a>' for pid in ids if pid in labels)
              for g, ids in GROUPS)
tabs = "".join(f'<a href="#{pid}" data-p="{pid}">{ic(pid, 15)}{label}</a>' for pid, label, *_ in pages)
secs = "".join(f'<section id="p-{pid}"><header><h1>{title}</h1><p>{intro}</p></header>{html}</section>' for pid, _, title, intro, html in pages)
labels_js = ",".join(f'"{pid}":"{label}"' for pid, label, *_ in pages)
built = pd.Timestamp.now().strftime("%d %b %Y, %H:%M")
page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Food Safety Dashboard</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<script>if(window.self!==window.top)document.documentElement.classList.add('embed')</script>
<script>{get_plotlyjs()}</script>
<style>
/* Layout: warm grey canvas, left menu with keyline icons, one white panel; cards have a grey title strip and a white body */
:root{{--bg:#f4f3f1;--panel:#fff;--card:#fafaf9;--ink:#1c1917;--mute:#78716c;--line:#e7e5e4;--accent:#ff6a1a;--accent-soft:#fff1e8;
 --good:#039855;--good-soft:#ecfdf3;--bad:#d92d20;--bad-soft:#fef3f2}}
*{{box-sizing:border-box}}
body{{margin:0;font-family:Inter,system-ui,sans-serif;background:var(--bg);color:var(--ink);-webkit-font-smoothing:antialiased;font-size:14px}}
.ic{{flex:none;vertical-align:middle}}
.app{{display:grid;grid-template-columns:248px minmax(0,1fr);gap:8px;padding:8px;min-height:100vh}}
aside{{position:sticky;top:8px;height:calc(100vh - 16px);display:flex;flex-direction:column;padding:12px 10px;overflow-y:auto}}
.brand{{display:flex;align-items:center;gap:10px;padding:4px 8px 14px}}
.logo{{width:36px;height:36px;border-radius:10px;background:var(--accent);color:#fff;display:grid;place-items:center;box-shadow:inset 0 -2px 0 rgba(0,0,0,.15)}}
.brand small{{display:block;color:var(--mute);font-size:11.5px}} .brand b{{font-size:15px;font-weight:700}}
.find{{display:flex;align-items:center;gap:8px;background:#fff;border:1px solid var(--line);border-radius:10px;padding:8px 10px;color:var(--mute);margin-bottom:6px}}
.find input{{border:0;outline:0;font:inherit;width:100%;background:none;color:var(--ink)}}
.grp{{margin:16px 10px 6px;font-size:11px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:#a8a29e}}
aside nav a{{display:flex;align-items:center;gap:10px;padding:9px 10px;border-radius:10px;color:#44403c;text-decoration:none;font-weight:500;border:1px solid transparent}}
aside nav a:hover{{background:#ebe9e6}} aside nav a.on{{background:#fff;border-color:var(--line);color:var(--ink);box-shadow:0 1px 2px rgba(28,25,23,.06)}}
aside nav a.on .ic{{color:var(--accent)}}
.foot{{margin-top:auto;padding:14px 8px 0;border-top:1px solid var(--line);font-size:12px;color:var(--mute);line-height:1.6}} .foot b{{color:var(--ink);font-weight:600}}
.panel{{background:var(--panel);border:1px solid var(--line);border-radius:16px;min-width:0}}
.bar{{display:flex;align-items:center;gap:14px;padding:12px 22px;border-bottom:1px solid var(--line);font-size:13px;color:var(--mute);position:sticky;top:0;background:rgba(255,255,255,.94);backdrop-filter:blur(6px);border-radius:16px 16px 0 0;z-index:4}}
.bar .crumb{{display:flex;align-items:center;gap:6px;color:var(--ink);font-weight:500}} .bar .sp{{margin-left:auto}}
.bar .chip{{display:flex;align-items:center;gap:6px}} .bar a.chip{{color:var(--accent);font-weight:500;text-decoration:none}}
.tabs{{display:none}}
main{{padding:22px 22px 40px}}
section{{display:none}} section.on{{display:block;animation:in .25s ease}} @keyframes in{{from{{opacity:0;transform:translateY(4px)}}}}
section header{{margin:0 0 18px}} section header h1{{font-size:22px;font-weight:700;margin:0 0 4px;letter-spacing:-.01em}} section header p{{color:var(--mute);margin:0}}
h2{{font-size:15px;font-weight:600;margin:28px 0 12px}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-bottom:14px}}
.kpi{{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:14px 16px}}
.kpi span{{display:flex;align-items:center;gap:7px;color:var(--mute);font-size:12.5px;font-weight:500}} .kpi span .ic{{color:var(--accent)}}
.kpi b{{display:block;font-size:28px;font-weight:700;letter-spacing:-.02em;margin:10px 0 6px}}
.kpi small{{display:flex;align-items:center;gap:6px;color:var(--mute);font-size:12px}}
.pill{{font-style:normal;font-weight:600;font-size:11.5px;padding:2px 7px;border-radius:999px;background:var(--accent-soft);color:var(--accent)}}
.pill.good{{background:var(--good-soft);color:var(--good)}} .pill.bad{{background:var(--bad-soft);color:var(--bad)}}
.grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-bottom:12px}} .grid.r21{{grid-template-columns:minmax(0,2fr) minmax(0,1fr)}} .grid.three{{grid-template-columns:repeat(3,minmax(0,1fr))}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;margin:0;min-width:0;padding:0 4px 4px;display:flex;flex-direction:column}} .card.wide{{grid-column:1/-1}}
.card h3{{display:flex;align-items:center;gap:8px;font-size:13.5px;font-weight:500;color:#44403c;margin:0;padding:11px 10px}} .card h3 .ic{{color:var(--mute)}}
.card h3 i{{margin-left:auto;color:#a8a29e;display:flex}}
.card .body{{background:#fff;border:1px solid var(--line);border-radius:11px;padding:12px 14px 10px;flex:1}}
.card>p{{font-size:13px;color:#44403c;line-height:1.6;margin:0 0 8px;padding:0 10px}}
.card img{{display:block;width:100%;height:auto;border-radius:6px}} figcaption{{color:var(--mute);font-size:12px;margin-top:8px}}
.feed{{list-style:none;margin:0;padding:0}} .feed li{{display:flex;align-items:center;gap:12px;padding:10px 0;border-bottom:1px solid #f0efed}} .feed li:last-child{{border:0}}
.feed div{{min-width:0;flex:1}} .feed b{{display:block;font-weight:500;font-size:13.5px}} .feed small{{color:var(--mute);font-size:12px}}
.feed strong{{font-weight:600;font-variant-numeric:tabular-nums}} .feed strong.bad{{color:var(--bad)}} .feed strong.ok{{color:var(--good)}}
.dot{{width:30px;height:30px;border-radius:50%;display:grid;place-items:center;flex:none}} .dot.bad{{background:var(--bad-soft);color:var(--bad)}} .dot.ok{{background:var(--good-soft);color:var(--good)}}
.mono{{font-family:ui-monospace,Consolas,monospace;font-size:12px!important;color:var(--mute)!important}} a{{color:var(--accent)}}
.tw{{overflow-x:auto;background:#fff;border:1px solid var(--line);border-radius:11px}} table{{border-collapse:collapse;width:100%;font-size:13px}} th,td{{text-align:left;padding:9px 12px;border-bottom:1px solid #f0efed}} th{{color:var(--mute);font-weight:500;font-size:12px}}
.card>figcaption{{padding:0 10px 8px}}
/* inside the Project Hub (it has its own menu): no second sidebar, page tabs instead */
.embed .app{{grid-template-columns:1fr;padding:0}} .embed aside{{display:none}} .embed .panel{{border:0;border-radius:0}}
.embed .tabs{{display:flex;gap:4px;padding:8px 18px;border-bottom:1px solid var(--line);overflow-x:auto}}
.tabs a{{display:flex;align-items:center;gap:6px;padding:7px 12px;border-radius:9px;color:#57534e;text-decoration:none;font-weight:500;white-space:nowrap;font-size:13px}}
.tabs a.on{{background:var(--accent-soft);color:var(--accent)}}
@media (max-width:980px){{.app{{grid-template-columns:1fr;padding:0}} aside{{display:none}} .tabs{{display:flex;gap:4px;padding:8px 12px;border-bottom:1px solid var(--line);overflow-x:auto}}
 .panel{{border-radius:0;border:0}} main{{padding:16px}} .grid,.grid.r21,.grid.three{{grid-template-columns:1fr}} .bar .chip.hide{{display:none}}}}
</style></head><body>
<div class="app">
<aside>
 <div class="brand"><div class="logo">{ic("leaf", 20)}</div><div><small>Chicago, 2022-2025</small><b>Food Safety</b></div></div>
 <label class="find">{ic("search", 16)}<input id="q" placeholder="Jump to a page" autocomplete="off"></label>
 <nav>{nav}</nav>
 <div class="foot"><b>Exploratory Data Analytics (PEC)</b><br>Data: PostgreSQL warehouse (dw)<br>Aryan, Omkar, Vishwaraj, Rushikesh</div>
</aside>
<div class="panel">
 <div class="bar"><span class="crumb">{ic("home", 15)}<span id="crumb">Overview</span></span><span class="sp"></span>
  <span class="chip hide">{ic("clock", 15)}Built {built}</span><a class="chip" href="javascript:location.reload()">{ic("refresh", 15)}Reload</a></div>
 <nav class="tabs">{tabs}</nav>
 <main>{secs}</main>
</div></div>
<script>
const labels={{{labels_js}}};
function show(p){{if(!document.getElementById('p-'+p))p='overview';document.querySelectorAll('section').forEach(s=>s.classList.toggle('on',s.id==='p-'+p));
 document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('on',a.dataset.p===p));document.getElementById('crumb').textContent=labels[p];
 setTimeout(()=>document.querySelectorAll('#p-'+p+' .js-plotly-plot').forEach(x=>Plotly.Plots.resize(x)),40);window.scrollTo(0,0);}}
window.addEventListener('hashchange',()=>show(location.hash.slice(1)));show(location.hash.slice(1));
const q=document.getElementById('q');
q.addEventListener('input',e=>{{const v=e.target.value.toLowerCase();
 document.querySelectorAll('aside nav a').forEach(a=>a.style.display=a.textContent.toLowerCase().includes(v)?'':'none');}});
q.addEventListener('keydown',e=>{{if(e.key==='Enter'){{const a=[...document.querySelectorAll('aside nav a')].find(a=>a.style.display!=='none');if(a)location.hash=a.dataset.p;}}}});
</script></body></html>"""
out = ROOT / "dashboard" / "food_safety_dashboard.html"
out.write_text(page, encoding="utf-8")
print("written", out.relative_to(ROOT), f"{out.stat().st_size / 1e6:.1f} MB")
