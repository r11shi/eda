"""Screenshots of chosen notebook cells (the note above + the output, no code) for the member guides and slides -> docs/images/notebook_shots/*.png

Each shot: the chosen cells are exported to HTML with nbconvert (JupyterLab style), opened in headless Edge,
captured, and the white space around them is cropped.

    python build_docs/make_notebook_shots.py        (Windows; needs nbconvert, pillow and Microsoft Edge)
"""
import json
import subprocess
import tempfile
from pathlib import Path

import nbformat
from nbconvert import HTMLExporter
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "images" / "notebook_shots"
EDGE = next(p for p in [Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
                        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")] if p.exists())
SHOTS = {  # name: (notebook, cell indices)
    "a1_profiling_values": ("01_data_curation", [6, 7]),
    "a2_counts_before_after": ("01_data_curation", [13, 14]),
    "a3_summary_statistics": ("02_eda", [4, 5]),
    "a4_time_trends": ("02_eda", [16, 17, 18]),
    "v1_split_by_time": ("07_regression", [4, 5]),
    "v2_simple_regression": ("07_regression", [7, 8]),
    "v3_regression_scores": ("07_regression", [9, 10, 11]),
    "v4_apriori": ("08_association_mining", [10, 11]),
    "v5_fpgrowth_compare": ("08_association_mining", [13, 14, 15]),
    "v6_rule_selection": ("08_association_mining", [17, 18]),
    "r1_grid_search": ("09_decision_tree", [12, 13, 14]),
    "r2_final_scores": ("09_decision_tree", [16, 17]),
    "r3_confusion_roc": ("09_decision_tree", [18, 19]),
    "r4_importance": ("09_decision_tree", [20, 21]),
    "r5_tree": ("09_decision_tree", [24, 25]),
    "r6_gini_by_hand": ("09_decision_tree", [30, 31]),
    # extra shots for the presentation (one per assignment item)
    "a5_missing_values": ("01_data_curation", [4, 5]),
    "a6_facility_groups": ("01_data_curation", [18, 19]),
    "a7_histograms": ("02_eda", [6, 7]),
    "a8_categories": ("02_eda", [12, 13]),
    "a9_geography": ("02_eda", [22, 23]),
    "a10_outcomes": ("02_eda", [26, 27]),
    "v7_residuals": ("07_regression", [12, 13]),
    "v8_coefficients": ("07_regression", [14, 15]),
    "v9_diagnostics": ("07_regression", [18, 19]),
    "v10_outliers": ("07_regression", [20, 21]),
    "v11_item_support": ("08_association_mining", [6, 7]),
    "v12_rules_chart": ("08_association_mining", [19, 20]),
    "v13_final_rules": ("08_association_mining", [22, 23]),
    "r7_settings": ("09_decision_tree", [7, 8]),
    "r8_paths": ("09_decision_tree", [26, 27]),
}
EXTRA_CSS = "<style>body{margin:0;padding:18px 22px;background:#fff}.jp-Notebook{padding:0!important}" \
            ".jp-Cell{max-width:1060px}.jp-OutputArea-output img{max-width:100%!important;height:auto}</style>"

OUT.mkdir(parents=True, exist_ok=True)
exporter = HTMLExporter(template_name="lab", exclude_input=True, exclude_input_prompt=True, exclude_output_prompt=True)  # output only
tmp = Path(tempfile.mkdtemp())
for name, (nb_name, cells) in SHOTS.items():
    nb = nbformat.read(ROOT / "notebooks" / f"{nb_name}.ipynb", as_version=4)
    part = nbformat.v4.new_notebook(metadata=nb.metadata)
    part.cells = [nb.cells[i] for i in cells]
    for c in part.cells:   # drop warnings printed to stderr: they are noise in a picture
        if c.cell_type == "code":
            c.outputs = [o for o in c.outputs if not (o.get("output_type") == "stream" and o.get("name") == "stderr")]
    html, _ = exporter.from_notebook_node(part)
    page = tmp / f"{name}.html"
    page.write_text(html.replace("</head>", EXTRA_CSS + "</head>"), encoding="utf-8")
    raw = tmp / f"{name}_raw.png"
    for attempt in range(3):
        subprocess.run([str(EDGE), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                        f"--user-data-dir={tmp / f'ud_{name}_{attempt}'}", "--window-size=1120,4200",
                        "--force-device-scale-factor=1.5", "--virtual-time-budget=4000",
                        f"--screenshot={raw}", page.as_uri()], timeout=120, capture_output=True)
        if raw.exists():
            break
    im = Image.open(raw).convert("RGB")
    bbox = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255))).point(lambda v: 255 if v > 8 else 0).getbbox()
    if bbox:
        pad = 18
        im = im.crop((max(bbox[0] - pad, 0), max(bbox[1] - pad, 0), min(bbox[2] + pad, im.width), min(bbox[3] + pad, im.height)))
    if im.height > 2600:   # very tall outputs: keep the top part
        im = im.crop((0, 0, im.width, 2600))
    im.save(OUT / f"{name}.png", optimize=True)
    print(f"{name}: {im.width}x{im.height}")
