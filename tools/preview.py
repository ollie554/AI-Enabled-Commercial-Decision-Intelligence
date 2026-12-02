"""Render static design previews from PBIR layout and original analysis outputs."""
import csv
from html import escape
import json
from pathlib import Path
from statistics import mean
import sys
import textwrap

ROOT = Path(sys.argv[1])


def read(project, name):
    with (project / "outputs" / f"{name}.csv").open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def number(rows, key):
    return sum(float(row[key]) for row in rows)


def gbp(x):
    return f"£{x:,.0f}" if x >= 0 else f"−£{-x:,.0f}"


def pct(x):
    return f"{x:.1%}"


def content(project, name):
    source = read(project, "synthetic_data")
    sql = read(project, "sql_summary")
    info = {}
    charts = {}
    grids = {}
    if name.startswith("commercial"):
        region = [r["region"] for r in sql]
        sample = [r for r in source if r["region"] == "South"] if DETAIL else source
        revenue, profit = number(sample, "revenue"), number(sample, "profit")
        info.update({"Net Revenue": gbp(revenue), "Gross Profit": gbp(profit), "Gross Margin": pct(profit/revenue),
                     "Loss-making Lines": str(sum(float(r["profit"]) < 0 for r in sample)),
                     "Selected Cap": "30.0%", "Selected Elasticity": "0",
                     "Scenario Gross Profit": gbp(profit), "Profit Change": "£0"})
        charts = {
            "Net revenue and gross profit by region": (region, [("Net revenue", [float(r["revenue"]) for r in sql]),
                                                               ("Gross profit", [float(r["profit"]) for r in sql])], "£m"),
            "Baseline and scenario gross profit": (region, [(k, [float(r["profit"]) for r in sql])
                                                             for k in ("Baseline", "Scenario")], "£m"),
            "Gross profit change by region": (region, [("Change", [0]*3)], "£m")}
        grids["Right-click a region to drill through to sales lines"] = (
            ["Region", "Gross margin", "Lost gross profit", "Loss-making lines"],
            [[r["region"], f'{float(r["margin_pct"]):.1f}%',
              gbp(number([s for s in source if s["region"] == r["region"] and float(s["profit"]) < 0], "profit")),
              sum(s["region"] == r["region"] and float(s["profit"]) < 0 for s in source)] for r in sql])
        grids["Source records"] = (["Region", "Line ID", "Units", "List price", "Unit cost", "Discount", "Revenue", "Profit"],
            [[r["region"], i, r["units"], gbp(float(r["list_price"])), gbp(float(r["unit_cost"])), pct(float(r["discount"])),
              gbp(float(r["revenue"])), gbp(float(r["profit"]))] for i, r in enumerate(source, 1) if r["region"] == "South"])
    elif name.startswith("revenue"):
        sample = [r for r in source if r["stage"] == "Proposal"] if DETAIL else source
        q = read(project, "holdout_revenue_gbp_thousands")
        errors = {r[""]: float(r["weighted_absolute_error"]) for r in read(project, "forecast_validation")}
        info = {"Opportunity Value": gbp(number(sample, "amount")), "Weighted Forecast": gbp(number(sample, "weighted")),
                "Booked Revenue": gbp(number(sample, "actual")), "Win Rate": pct(number(sample, "won")/len(sample)),
                "Holdout Actual": gbp(number(q, "actual")*1000), "Weighted Forecast WAPE": pct(errors["weighted"]),
                "Calibrated Forecast WAPE": pct(errors["calibrated"])}
        charts = {
            "Forecast and booked revenue by quarter": ([r["quarter"] for r in sql],
                [(k.title(), [float(r[k]) for r in sql]) for k in ("forecast", "actual")], "£m"),
            "Quarterly holdout revenue comparison": ([r["quarter"] for r in q],
                [(k.title(), [float(r[k])*1000 for r in q]) for k in ("actual", "weighted", "calibrated")], "£m")}
        stages = sorted({r["stage"] for r in source})
        samples = [[r for r in source if r["stage"] == stage] for stage in stages]
        grids["Right-click a stage to drill through to opportunities"] = (["Stage", "Opportunity value", "Win rate"],
            [[stage, gbp(number(s, "amount")), pct(number(s, "won")/len(s))] for stage, s in zip(stages, samples)])
        grids["Source records"] = (["Stage", "Quarter", "Line ID", "Value", "Probability", "Weighted", "Won", "Booked"],
            [[r["stage"], r["quarter"], i, gbp(float(r["amount"])), pct(float(r["probability"])),
              gbp(float(r["weighted"])), r["won"], gbp(float(r["actual"]))]
             for i, r in enumerate(source, 1) if r["stage"] == "Proposal"])
    else:
        sample = [r for r in source if r["segment"] == "A"] if DETAIL else source
        evaluation = read(project, "holdout_review_outcomes")
        queue = read(project, "ai_review_queue")
        info = {"Exposure": gbp(number(sample, "exposure")), "Net Billing Variance": gbp(number(sample, "variance")),
                "Flagged Lines": str(int(number(sample, "flag"))), "Flag Rate": pct(number(sample, "flag")/len(sample))}
        charts["Billing exposure by segment"] = ([r["segment"] for r in sql], [("Exposure", [float(r["exposure"]) for r in sql])], "£k")
        for k in ["Precision", "Recall"]:
            series = sorted({r["Method"] for r in evaluation}, reverse=True)
            charts[f"{k} by review budget"] = ([25, 50, 100, 150],
                [(m, [float(r[k]) for r in evaluation if r["Method"] == m]) for m in series], "%")
        grids["Holdout outcomes by method and budget"] = (
            ["Budget", "Method", "True positives", "False positives", "Missed anomalies", "Exposure reviewed"],
            [[r[k] for k in ("Review Budget", "Method", "True Positives", "False Positives", "Missed Anomalies")]
             + [gbp(float(r["Exposure Reviewed"]))] for r in evaluation])
        grids["Review candidates"] = (
            ["Rank", "Segment", "Expected price", "Billed price", "Units", "Variance", "Exposure", "AI score"],
            [[i, r["segment"], f'£{float(r["expected"]):.2f}', f'£{float(r["billed"]):.2f}', r["units"],
              gbp(float(r["variance"])), gbp(float(r["exposure"])), f'{float(r["ai_score"]):.4f}']
             for i, r in enumerate(queue, 1)])
        grids["Right-click a segment to drill through to billing lines"] = (["Segment", "Net variance", "Flags", "Flag rate"],
            [[g, gbp(number(s, "variance")), int(number(s, "flag")), pct(number(s, "flag")/len(s))]
             for g in sorted({r["segment"] for r in source}) for s in [[r for r in source if r["segment"] == g]]])
        grids["Source records"] = (["Segment", "Line ID", "Expected price", "Billed price", "Units", "Variance", "Exposure", "Flag"],
            [[r["segment"], i, f'£{float(r["expected"]):.2f}', f'£{float(r["billed"]):.2f}', r["units"],
              gbp(float(r["variance"])), gbp(float(r["exposure"])), r["flag"]]
             for i, r in enumerate(source, 1) if r["segment"] == "A"])
    return info, charts, grids


def svg_chart(spec, line_chart=False):
    labels, series, unit = spec
    colors = ["#087e82", "#526ed0", "#d38c31"]
    scale = {"£m":1e6, "£k":1e3, "%":.01}[unit]
    top = max(max(x) for _, x in series) or scale
    top = 1 if unit == "%" else top * 1.12
    legend = "".join(f'<span style="color:{colors[i]}">● {escape(title)}</span>' for i,(title,_) in enumerate(series))
    svg = ['<svg viewBox="0 0 540 220" preserveAspectRatio="none" role="img">']
    for i in range(5):
        y = 174 - i*38
        label = f"{top*i/4/scale:.1f}".rstrip("0").rstrip(".")
        svg.append(f'<line x1="48" y1="{y}" x2="520" y2="{y}" stroke="#dae3ec"/><text x="40" y="{y+4}" text-anchor="end">{label}</text>')
    group = 470 / len(labels)
    width = min(42, group * .70 / len(series))
    for j, label in enumerate(labels):
        midpoint = 49 + group*(j+.5)
        svg.append(f'<text x="{midpoint}" y="199" text-anchor="middle">{escape(str(label))}</text>')
        if line_chart:
            continue
        for i, (_, vals) in enumerate(series):
            h = vals[j] / top * 152
            x = midpoint - width * len(series)/2 + i*width
            svg.append(f'<rect x="{x}" y="{174-h}" width="{width-2}" height="{h}" rx="2" fill="{colors[i]}"/>')
    if line_chart:
        for i, (_, vals) in enumerate(series):
            points = [(49 + group*(j+.5), 174 - value/top*152) for j, value in enumerate(vals)]
            coordinates = " ".join(f"{x},{y}" for x, y in points)
            svg.append(f'<polyline points="{coordinates}" fill="none" stroke="{colors[i]}" stroke-width="2.7"/>')
            for x, y in points:
                svg.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{colors[i]}"/>')
    return f'<div class="legend">{escape(unit)} · {legend}</div>' + "".join(svg) + "</svg>"


def get_props(visual, location, name):
    return visual.get(location, {}).get(name, [{}])[0].get("properties", {})


def expr(props, name):
    return props[name]["expr"]["Literal"]["Value"].strip("'")


def render(v, data):
    item = v["visual"]
    pos = v["position"]
    kind = item["visualType"]
    layout = ";".join(f"{css}:{pos[axis]}px" for css, axis in [("left","x"),("top","y"),("width","width"),("height","height")])
    title = get_props(item, "visualContainerObjects", "title")
    heading = expr(title, "text") if title else ""
    info, charts, grids = data
    block = f'<h2>{escape(heading)}</h2>' if heading else ""
    if kind == "textbox":
        paragraphs = get_props(item, "objects", "general")["paragraphs"]
        css = "hero" if pos["y"] == 18 else "note"
        block = "".join(f'<p>{escape(p["textRuns"][0]["value"])}</p>' for p in paragraphs)
        kind = css
    elif kind == "slicer":
        title = expr(get_props(item, "objects", "header"), "text")
        default = "30%" if title.startswith("Discount cap") else "0" if title.startswith("Elasticity") else "All"
        block = f'<h2>{escape(title)}</h2><div class="selection">{default}<span>⌄</span></div>'
    elif kind == "cardVisual":
        measure = item["query"]["queryState"]["Data"]["projections"][0]["nativeQueryRef"]
        block = f'<h2>{escape(measure)}</h2><strong>{escape(info[measure])}</strong>'
    elif kind == "tableEx":
        headers, body = grids[heading]
        lines = max(3, int((pos["height"] - 70) / 30))
        block += "<table><thead><tr>" + "".join(f"<th>{escape(h)}</th>" for h in headers) + "</tr></thead><tbody>"
        block += "".join("<tr>" + "".join(f"<td>{escape(str(x))}</td>" for x in row) + "</tr>" for row in body[:lines])
        block += "</tbody></table>"
    elif kind == "actionButton":
        block = "← Back"
    else:
        block += svg_chart(charts[heading], kind == "lineChart")
    return f'<section class="{kind}" style="{layout}">{block}</section>'


def svg_preview(visuals, data):
    info, charts, grids = data
    drawing = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 760" width="1280" height="760">',
               '<style>text{font-family:Segoe UI,Arial,sans-serif}</style>',
               '<rect width="1280" height="760" fill="#eaf0f6"/>']

    def rect(x, y, w, h, fill, radius=0):
        drawing.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}"/>')

    def label(x, y, value, size=14, color="#142d43", weight=400):
        drawing.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}">{escape(str(value))}</text>')

    for v in visuals:
        pos = v["position"]
        x, y, w, h = (pos[k] for k in ("x", "y", "width", "height"))
        item = v["visual"]
        kind = item["visualType"]
        title = get_props(item, "visualContainerObjects", "title")
        heading = expr(title, "text") if title else ""
        rect(x, y, w, h, "#ffffff", 8)
        if heading:
            label(x+15, y+25, heading, weight=650)
        if kind == "textbox":
            first, second = [p["textRuns"][0]["value"] for p in get_props(item, "objects", "general")["paragraphs"]]
            if y == 18:
                rect(x, y, w, h, "#102940", 8)
                label(x+18, y+31, first, 25, "#ffffff", 700)
                label(x+18, y+54, second, 14, "#e2edf7")
            else:
                rect(x+1, y+7, 4, h-14, "#117d83", 2)
                label(x+15, y+24, first, 16, "#116973", 700)
                for i, line in enumerate(textwrap.wrap(second, width=max(20, (w-32)//8))):
                    label(x+15, y+47+i*17, line, 14)
        elif kind == "slicer":
            title = expr(get_props(item, "objects", "header"), "text")
            label(x+15, y+25, title, weight=650)
            rect(x+15, y+34, w-30, 31, "#eaf0f6", 4)
            default = "30%" if title.startswith("Discount cap") else "0" if title.startswith("Elasticity") else "All"
            label(x+25, y+55, default)
            label(x+w-40, y+55, "⌄")
        elif kind == "cardVisual":
            metric = item["query"]["queryState"]["Data"]["projections"][0]["nativeQueryRef"]
            rect(x+7, y+4, w-14, 3, "#117d83", 2)
            label(x+16, y+34, metric, 15, weight=650)
            label(x+16, y+78, info[metric], 34, "#0b6472", 700)
        elif kind == "tableEx":
            cols, body = grids[heading]
            cell = (w-28)/len(cols)
            row_height = 19 if heading.startswith("Holdout outcomes") else 28
            visible = min(len(body), (h-64)//row_height)
            rect(x+14, y+36, w-28, 26, "#e7f0f6", 3)
            for j, name in enumerate(cols):
                label(x+21+j*cell, y+54, name, 12, weight=650)
            for i, row in enumerate(body[:visible]):
                if i % 2 == 0:
                    rect(x+14, y+63+i*row_height, w-28, row_height, "#f3f7fa")
                for j, value in enumerate(row):
                    label(x+21+j*cell, y+77+i*row_height, value, 12)
        elif kind == "actionButton":
            label(x+48, y+30, "← Back", 15, weight=650)
        else:
            names, series, unit = charts[heading]
            chart = svg_chart(charts[heading], kind == "lineChart").split('<svg', 1)[1]
            drawing.append(f'<svg x="{x+7}" y="{y+57}" width="{w-14}" height="{h-59}" font-size="12"'+chart)
            label(x+15, y+46, unit, 12, "#536477")
            offset = x+44
            for (legend, _), color in zip(series, ["#087e82", "#526ed0", "#d38c31"]):
                label(offset, y+46, "● " + legend, 12, color)
                offset += 24 + len(legend)*7
    rect(0, 720, 1280, 40, "#102940")
    label(24, 745, "Static design preview  •  Synthetic data  •  Power BI Desktop rendering pending", 14, "#ffffff")
    return "".join(drawing) + "</svg>"


CSS = """
*{box-sizing:border-box}body{margin:0;font-family:'Segoe UI',sans-serif;background:#eaf0f6;color:#142d43}
main{width:1280px;height:720px;position:relative}
section{position:absolute;background:white;border:1px solid #dce6ef;border-radius:8px;padding:12px 15px;overflow:hidden}
.hero{background:#102940;color:white;border:0;padding:8px 18px}.hero p:first-child{font-size:28px;font-weight:700;margin:0 0 2px}
.hero p:last-child{font-size:15px;margin:0;color:#dbe8f4}.note{border-left:4px solid #117d83}
.note p{font-size:15px;margin:0;line-height:1.4}.note p:first-child{color:#116973;font-weight:700;margin-bottom:4px;font-size:17px}
h2{font-size:15px;margin:0 0 9px;font-weight:650}.cardVisual strong{display:block;color:#0b6472;font-size:32px;margin-top:6px}
.cardVisual{border-top:3px solid #117d83}.selection{padding:5px 8px;border:1px solid #dce6ef;border-radius:4px;font-size:14px}.selection span{float:right}
.legend{display:flex;gap:13px;font-size:12px;color:#536477}svg{width:100%;height:calc(100% - 44px);margin-top:6px}
svg text{font:12px 'Segoe UI',sans-serif;fill:#38506a}table{border-collapse:collapse;width:100%;font-size:13px}th,td{padding:6px 7px;text-align:left;white-space:nowrap}
th{background:#e7f0f6;color:#26465d}tr:nth-child(even){background:#f3f7fa}.actionButton{text-align:center;font-weight:700}
footer{width:1280px;background:#102940;color:white;padding:8px 24px;font-size:13px}
"""

for project in sorted(ROOT.glob("*-*/")):
    pages = project / "Portfolio.Report" / "definition" / "pages"
    if not pages.is_dir():
        continue
    out = project / "previews"
    out.mkdir(exist_ok=True)
    for i, page in enumerate(json.loads((pages / "pages.json").read_text(encoding="utf-8"))["pageOrder"], 1):
        folder = pages / page
        config = json.loads((folder / "page.json").read_text(encoding="utf-8"))
        DETAIL = "pageBinding" in config
        data = content(project, project.name)
        visuals = [json.loads(v.read_text(encoding="utf-8")) for v in sorted((folder / "visuals").glob("*/visual.json"))]
        sections = (render(v, data) for v in visuals)
        filename = f'{i:02d}-' + config["displayName"].lower().replace(" ", "-")
        html = '<!doctype html><meta charset=utf-8><style>' + CSS + '</style><main>' + "".join(sections)
        html += '</main><footer>Static design preview • Synthetic data • Power BI Desktop rendering pending</footer>'
        (out / f"{filename}.html").write_text(html, encoding="utf-8")
        (out / f"{filename}.svg").write_text(svg_preview(visuals, data), encoding="utf-8")
