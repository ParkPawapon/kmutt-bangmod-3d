"""Build a local, script-free field guide from the exterior register and model sheets."""

import argparse
import csv
import json
import re
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "references/field-guide.html"
FIELDS = ("front", "side", "rear", "roof", "grounds")
VIEWS = ("north", "east", "south", "west", "roof-oblique")
STYLE = """
*{box-sizing:border-box}
body{margin:0;color:#202e30;background:#f4f3ed;font:16px/1.48 system-ui,sans-serif}
main,header>div{max-width:1280px;margin:auto;padding:32px clamp(16px,4vw,52px)}
header{background:#193b3e;color:#fffefa}
h1,h2,h3,p,figure,dl,dd{margin:0}
h1{font-size:clamp(32px,6vw,68px);letter-spacing:-.045em;line-height:1.12;margin:12px 0 18px}
header p{color:#deeeea;max-width:76ch}
header a{color:inherit}
small,dt{font-size:13px;font-weight:650;letter-spacing:.055em;text-transform:uppercase}
small{color:#ffbd74}
nav{display:flex;flex-wrap:wrap;gap:6px;margin:14px 0}
nav a{font-size:14px;padding:8px 11px;border:1px solid #91b1aa;border-radius:4px;text-decoration:none}
summary{cursor:pointer;font-weight:600;margin:12px 0}
details div{padding:7px 0}details a{display:inline-block;padding:3px 5px}
nav a:hover,nav a:focus{background:#ffe9c7;color:#143336}
a{color:#00655d;text-underline-offset:3px}
a:hover,a:focus{color:#a13511}
article{border-top:4px solid #214347;background:white;padding:clamp(15px,2vw,28px);margin:0 0 28px}
article:target{border-color:#df6b36}
h2{font-size:clamp(22px,2.5vw,32px);letter-spacing:-.025em;line-height:1.24}
h2 b{color:#9f411b;margin-right:.6em}
.meta,figcaption,footer{font-size:14px;color:#506668}
.meta{margin:6px 0 14px}
.plates{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin:22px 0}
figure a{display:block;aspect-ratio:960/750;background-color:#edece8;background-size:600% 700%}
figcaption{text-align:center;margin-top:5px}
dl{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px;border-block:1px solid #dde3e0;padding:15px 0}
dl+p,p+p{margin-top:14px}
article p .meta{display:block;margin:4px 0 0}
dt{margin-bottom:6px}
dd a{display:block;width:fit-content;padding:3px 0;overflow-wrap:anywhere}
.partial{color:#86521b}
table{border-collapse:collapse;font-size:14px;max-width:100%;margin-top:12px;font-variant-numeric:tabular-nums}
th,td{border-bottom:1px solid #e3eceb;padding:7px 12px 7px 0;text-align:left;overflow-wrap:anywhere}
@media(max-width:440px){table{width:100%;table-layout:fixed;font-size:13px}th,td{padding-right:4px}th:nth-child(2){width:42%}}
footer{display:flex;justify-content:space-between;gap:24px;margin-top:18px}
@media(max-width:810px){dl,.plates{grid-template-columns:repeat(2,1fr)}footer{flex-wrap:wrap;gap:10px}}
@media print{article{break-inside:avoid}*{print-color-adjust:exact}dl,.plates{grid-template-columns:repeat(5,1fr)}}
"""


def load_index(filename, key):
    with (ROOT / "data" / filename).open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if any(not all(r.values()) or None in r for r in rows):
        raise ValueError(f"Empty or extra column in {filename}")
    index = {r[key]: r for r in rows}
    if not index or len(index) != len(rows):
        raise ValueError(f"Empty or duplicate records in {filename}")
    return index


def link(url, text, caption, partial=False):
    parsed = urlsplit(url)
    host = parsed.hostname or ""
    if (
        parsed.scheme != "https"
        or not (host == "kmutt.ac.th" or host.endswith(".kmutt.ac.th"))
        or parsed.username is not None
        or "\\" in url
        or any(c.isspace() for c in url)
    ):
        raise ValueError(f"Unexpected reference URL {url}")
    klass = ' class="partial"' if partial else ""
    title = escape(caption)
    return f'<a{klass} href="{escape(url)}" title="{title}" referrerpolicy="no-referrer">{escape(text)}</a>'


def source_cell(value, sources):
    if value == "shared":
        return "Shared wall in plan"
    if value == "missing":
        return "No clear view"
    links = []
    for token in value.split():
        key = token.removeprefix("~")
        if key not in sources:
            raise ValueError(f"Unresolved source {key}")
        url, label, caption = sources[key]
        partial = token.startswith("~")
        links.append(
            link(url, label + (" · partial" if partial else ""), caption, partial)
        )
    return "".join(links)


def plates(index, code):
    row, column = divmod(index, 6)
    result = []
    for v in VIEWS:
        title = v.replace("-", " ").capitalize()
        path = f"../previews/elevations/{v}.webp"
        style = f"background-image:url({path});background-position:{column * 20}% {row * 100 / 6:.6f}%"
        result.append(
            f'<figure><a href="{path}" aria-label="{code} {title}, open full model sheet" style="{style}"></a><figcaption>{title}</figcaption></figure>'
        )
    return '<div class="plates">' + "".join(result) + "</div>"


def camera_plan(rows):
    """Keep inferred ground stations separate from the evidence links."""
    if len(rows) != 8 or len({r["sector"] for r in rows}) != 8:
        raise ValueError("Expected eight compass sectors per building")
    entries = []
    for row in rows:
        if row["status"] == "field check":
            continue
        entries.append(
            f'<tr><th scope="row">{escape(row["sector"])}</th>'
            f"<td>{escape(row['latitude'])}, {escape(row['longitude'])}</td>"
            f"<td>{float(row['bearingGridDeg']):.1f}°</td>"
            f"<td>{float(row['distanceToWallM']):.1f} m</td></tr>"
        )
    if not entries:
        return "<p class='meta'>No suitable viewpoint found on the sampled paths. Check on site.</p>"
    return f"""<details><summary>Possible ground views ({len(entries)} of 8 sectors)</summary>
<p class="meta">Plan estimates from mapped footpaths. Check sightlines, permission and access on site. Bearings use grid north.</p>
<table><thead><tr><th>Side</th><th>Latitude, longitude</th><th>Face</th><th>Wall</th></tr></thead>
<tbody>{"".join(entries)}</tbody></table></details>"""


def audit_notes(register, sources):
    notes = {}
    with (ROOT / "data/view-audit.csv").open(encoding="utf8", newline="") as stream:
        for row in csv.DictReader(stream):
            code, aspect = row["featureId"], row["aspect"]
            if aspect not in {"rear", "roof"} or (code, aspect) in notes:
                raise ValueError(f"Invalid view review: {code} {aspect}")
            value = register[code][aspect]
            status = (
                value
                if value in {"missing", "shared"}
                else (
                    "partial"
                    if all(v.startswith("~") for v in value.split())
                    else "visible"
                )
            )
            cameras = row["cameras"].split()
            if not cameras or not row["note"] or status != row["status"]:
                raise ValueError(f"Check view status: {code} {aspect}")
            names = []
            for number in cameras:
                url, label, caption = sources[f"V{number}"]
                names.append(link(url, label, caption))
            notes[code, aspect] = (
                f"<p><strong>{aspect.capitalize()}</strong> &nbsp; {escape(row['note'])} "
                f'<span class="meta">Views checked · {" · ".join(names)}</span></p>'
            )
    return notes


def generate():
    with (ROOT / "data/field-views.csv").open(encoding="utf8", newline="") as stream:
        shots = list(csv.DictReader(stream))
    register = load_index("exterior-views.csv", "featureId")
    photos = load_index("photo-sources.csv", "id")
    catalog = json.loads((ROOT / "data/buildings.json").read_bytes())
    tour = json.loads((ROOT / "references/tour.json").read_bytes())
    buildings = {r["featureId"]: r for r in catalog}
    atlases = {r["featureId"]: r["atlasSource"] for r in tour["buildings"]}
    if not register.keys() == buildings.keys() == atlases.keys() or len(register) != 39:
        raise ValueError("Missing building in the view register")
    sources = {
        f"V{c['cameraIndex']}": (c["source"], f"Tour {c['cameraIndex']}", c["label"])
        for c in tour["cameras"]
    }
    notes = audit_notes(register, sources)
    used = {
        v.removeprefix("~")
        for row in register.values()
        for field in FIELDS
        for v in row[field].split()
    }
    if set(photos) - used or len({p["sha256"] for p in photos.values()}) != len(photos):
        raise ValueError("Unused or repeated photographs")
    for number, (key, photo) in enumerate(photos.items(), 1):
        if (
            not re.fullmatch("[a-z][a-z0-9]*", key)
            or not re.fullmatch("[a-f0-9]{64}", photo["sha256"])
            or min(int(photo["width"]), int(photo["height"])) <= 0
        ):
            raise ValueError(f"Invalid photograph record {key}")
        link(photo["page"], photo["publisher"], photo["caption"])
        sources[key] = (
            photo["url"],
            f"Photo {number:02}",
            f"{photo['publisher']} — {photo['caption']}",
        )
    if photos["wind8"]["url"] != buildings["S9"]["heightSource"]:
        raise ValueError("S9 elevation source has changed")
    # render_elevations.py uses lexical order within a campus code (11 before 3).
    cells = {
        k: i
        for i, k in enumerate(
            sorted(buildings, key=lambda k: (k[0], int(k[1:].split("-")[0]), k))
        )
    }
    nav = []
    cards = []
    for code, item in buildings.items():
        if not re.fullmatch("[NS][0-9]+(?:-[a-z0-9]+)*", code):
            raise ValueError(f"Invalid feature ID {code}")
        row = register[code]
        sources["A"] = (
            atlases[code],
            "Directory",
            f"KMUTT building directory, {item['code']}",
        )
        cells_html = "".join(
            f"<div><dt>{field}</dt><dd>{source_cell(row[field], sources)}</dd></div>"
            for field in FIELDS
        )
        nav.append(f'<a href="#{code}">{code}</a>')
        name = escape(item["nameEn"])
        basis = escape(item["heightBasis"].replace("-", " "))
        cards.append(f"""<article id="{code}">
<h2><b>{code}</b>{name}</h2>
<p class="meta">Estimated height {item["heightM"]:g} m · {basis}</p>
<p>{escape(row["detail"])}</p>
{plates(cells[code], code)}
<dl>{cells_html}</dl>
{"".join(notes.get((code, aspect), "") for aspect in ("rear", "roof"))}
{camera_plan([r for r in shots if r["featureId"] == code])}
<footer><p><strong>Next photograph</strong> &nbsp; {escape(row["needsPhoto"])}</p><a href="#index">Index</a></footer>
</article>""")
    gaps = []
    for field in FIELDS:
        missing = [key for key in buildings if register[key][field] == "missing"]
        if missing:
            jumps = " ".join(f'<a href="#{code}">{code}</a>' for code in missing)
            gaps.append(
                f"<div><strong>{field.capitalize()} ({len(missing)})</strong> {jumps}</div>"
            )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src 'self' file:; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Bangmod · Exterior field guide</title><style>{STYLE}</style></head>
<body><header id="index"><div><small>KMUTT Bangmod &nbsp; / &nbsp; 35 campus codes &nbsp; / &nbsp; 39 models</small>
<h1>Exterior field guide</h1>
<p>Pick a building. The five views are renders from the model. Open the links beneath them for original campus photographs and panoramas. The front is the directory or public approach, which can face any direction.</p>
<nav aria-label="Buildings">{"".join(nav)}</nav>
<p>Partial views show only a fragment, a group of buildings or their setting. Hidden faces are estimates. The pictures span different years. See the <a href="../data/photo-sources.csv">photo credits</a> for all {len(photos)} photographs and panorama details and <a href="../NOTICE.txt">map credits</a> for the underlying data.</p>
<p><a href="../data/field-views.csv">Field plan for all 39 models</a> · Potential ground viewpoints are listed separately from photographs below.</p>
<p><a href="../data/view-audit.csv">Rear and roof review</a> · A camera listed under “Views checked” may show an obstruction. Only the links in the five columns count as photo evidence.</p>
<details><summary>Which views are missing?</summary>
<p>These building parts have no clear reference in the indicated direction. Partial views are listed separately on each building.</p>
{"".join(gaps)}</details></div></header>
<main>{chr(10).join(cards)}</main></body></html>
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    html = generate()
    if args.check:
        if TARGET.read_text(encoding="utf-8") != html:
            raise ValueError("Refresh the field guide with python src/view_guide.py")
    else:
        TARGET.write_text(html, encoding="utf-8", newline="\n")
    print("Checked 39 exterior records and five model views per building")
