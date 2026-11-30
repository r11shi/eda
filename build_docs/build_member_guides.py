"""The four member guides (one per team member): Markdown -> one HTML page each, ready to print to PDF.

    python build_docs/build_member_guides.py         (then print each HTML to PDF, e.g. with Edge --print-to-pdf)
"""
from pathlib import Path

from build_readme_html import FONTS, STYLE, to_html

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs" / "presentation" / "members"
PRINT = """
main{max-width:760px;padding-block:36px 48px}
h1{font-size:24px}h2{margin:30px 0 10px;padding-top:12px}
figure{margin:12px 0 16px}.fig svg{min-width:0;max-height:430px}.fig img{max-height:330px;object-fit:contain}
blockquote p{margin:0 0 6px}
@media print{@page{size:A4;margin:14mm 14mm}
 body{font-size:12.5px}main{padding:0;max-width:none}
 h2{break-after:avoid}figure,table,.tw,blockquote,li{break-inside:avoid}
 .fig{border:0;padding:0}}
"""
for md in sorted(SRC.glob("*.md")):
    body = to_html(md)
    page = ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{md.stem.replace("_", " ")}</title>{FONTS}<style>{STYLE}{PRINT}</style></head><body><main>'
            '<div class="top">Food Safety &amp; Restaurant Inspection Analytics · Exploratory Data Analytics (PEC) · Guide: Mrs. Shubhangi Kale</div>'
            f'{body}</main></body></html>\n')
    out = md.with_suffix(".html")
    out.write_text(page, encoding="utf-8")
    print("written", out.relative_to(ROOT))
