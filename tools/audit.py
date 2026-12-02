"""Check packaged evidence and model wiring with Python's standard library."""
import base64
import csv
import json
import math
import re
import sqlite3
import sys
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def equal(actual, expected):
    assert math.isclose(float(actual), float(expected), rel_tol=2e-10, abs_tol=1e-7), (actual, expected)


def relations_and_visuals(project, entry):
    report = project / load(entry)["artifacts"][0]["report"]["path"]
    reference = load(report / "definition.pbir")["datasetReference"]["byPath"]["path"]
    model = load((report / reference / "model.bim").resolve())["model"]
    tables = {}
    fields = {}
    for table in model["tables"]:
        name = table["name"]
        fields[name] = {k: {item["name"] for item in table.get(group, [])}
                        for k, group in (("Column", "columns"), ("Measure", "measures"))}
        expression = "\n".join(table["partitions"][0]["source"]["expression"])
        encoded = expression.split("Text.Combine({", 1)[1].split("})", 1)[0]
        csv_data = zlib.decompress(base64.b64decode("".join(re.findall(r'"([^"]+)"', encoded))), -15)
        data = list(csv.DictReader(csv_data.decode("utf-8").splitlines()))
        for column in table["columns"]:
            if column.get("type") == "calculated":
                assert column["name"] == "Profit Status Key"
                for row in data:
                    row[column["name"]] = "Loss-making" if float(row["Line Profit"]) < 0 else "Break-even or profitable"
            else:
                assert all(column["sourceColumn"] in row for row in data)
                convert = {"double": float, "int64": int, "string": str}[column["dataType"]]
                for row in data:
                    convert(row[column["sourceColumn"]])
        tables[name] = data
    for link in model["relationships"]:
        source = [row[link["fromColumn"]] for row in tables[link["fromTable"]]]
        target = [row[link["toColumn"]] for row in tables[link["toTable"]]]
        assert len(set(target)) == len(target), link
        assert set(source) <= set(target), link
    pages = report / "definition" / "pages"
    order = load(pages / "pages.json")["pageOrder"]
    projected = set()
    drill = []
    count = 0

    def check(field):
        kind, expression = next(iter(field.items()))
        entity = expression["Expression"]["SourceRef"]["Entity"]
        prop = expression["Property"]
        assert prop in fields[entity][kind], field
        return entity, prop, kind

    for page in order:
        doc = load(pages / page / "page.json")
        assert doc["name"] == page
        for path in (pages / page / "visuals").glob("*/visual.json"):
            visual = load(path)
            assert visual["name"] == path.parent.name
            x, y, w, h = (visual["position"][key] for key in ("x", "y", "width", "height"))
            assert min(x, y) >= 0 and min(w, h) > 0 and x+w <= doc["width"] and y+h <= doc["height"]
            roles = visual["visual"].get("query", {}).get("queryState", {})
            for role in roles.values():
                for projection in role["projections"]:
                    ref = check(projection["field"])
                    if "pageBinding" not in doc and visual["visual"]["visualType"] != "slicer":
                        projected.add(ref)
            count += 1
        if "pageBinding" in doc:
            bound = {f["name"]: f for f in doc["filterConfig"]["filters"]}
            for param in doc["pageBinding"]["parameters"]:
                assert bound[param["boundFilter"]]["field"] == param["fieldExpr"]
                drill.append(check(param["fieldExpr"]))
    assert set(drill) <= projected
    preview_files = list((project / "previews").glob("*.svg"))
    assert len(preview_files) == len(order)
    for path in preview_files:
        ET.parse(path)
    return tables, len(order), count, len(model["relationships"])


def run_sql(project, source):
    numeric = set(source[0]) - {"region", "segment", "stage", "quarter"}
    with sqlite3.connect(":memory:") as db:
        fields = list(source[0])
        db.execute("CREATE TABLE records (" + ", ".join(f"{f} {'REAL' if f in numeric else 'TEXT'}" for f in fields) + ")")
        db.executemany(f"INSERT INTO records VALUES ({','.join('?' for _ in fields)})", [tuple(r.values()) for r in source])
        actual = {r[0]: r[1:] for r in db.execute((project / "analysis.sql").read_text())}
    expected = {next(iter(r.values())): list(r.values())[1:] for r in read(project / "outputs/sql_summary.csv")}
    assert actual.keys() == expected.keys()
    for key in actual:
        for a, b in zip(actual[key], expected[key], strict=True):
            equal(a, b)


def pricing(project, tables, source):
    sales = tables["Sales"]
    assert len(sales) == len(source) == 2400
    mapping = {"List Unit Price":"list_price", "Unit Cost":"unit_cost", "Units":"units", "Discount":"discount",
               "Line Profit":"profit", "Line Revenue":"revenue"}
    for i, (line, raw) in enumerate(zip(sales, source, strict=True), 1):
        assert int(line["Line ID"]) == i and line["Region Key"] == raw["region"]
        for column, key in mapping.items():
            equal(line[column], raw[key])
        revenue = int(line["Units"]) * float(line["List Unit Price"]) * (1-float(line["Discount"]))
        equal(revenue, line["Line Revenue"])
        equal(revenue-int(line["Units"])*float(line["Unit Cost"]), line["Line Profit"])
    limits = {}
    for r in read(project / "outputs/elasticity_scenarios.csv"):
        cap, elasticity = float(r["cap"]), float(r["elasticity"])
        result = 0
        for line in sales:
            discount = float(line["Discount"])
            price = float(line["List Unit Price"])
            adjusted = price * (1 - min(cap, discount))
            units = int(line["Units"]) * (adjusted / (price * (1-discount))) ** -elasticity
            result += units * (adjusted - float(line["Unit Cost"]))
        equal(result, r["profit"])
        delta = result - sum(float(s["Line Profit"]) for s in sales)
        equal(delta, r["delta"])
        limits[cap] = min(limits.get(cap, delta), delta)
    assert max(limits, key=limits.get) == .15


def revenue(project, tables, source):
    assert len(tables["Opportunities"]) == len(source) == 1800
    for line, r in zip(tables["Opportunities"], source, strict=True):
        assert line["Quarter Key"] == r["quarter"] and line["Stage Key"] == r["stage"]
        equal(float(r["amount"])*float(r["probability"]), line["Weighted Value"])
        equal(float(r["amount"])*float(r["won"]), line["Booked Value"])
    holdout = tables["Forecast Holdout"]
    reference = {r[""]: r["weighted_absolute_error"] for r in read(project / "outputs/forecast_validation.csv")}
    for measure, key in [("Weighted GBP", "weighted"), ("Calibrated GBP", "calibrated")]:
        actual = sum(float(r["Actual GBP"]) for r in holdout)
        equal(sum(abs(float(r[measure]) - float(r["Actual GBP"])) for r in holdout)/actual, reference[key])


def contracts(project, tables, source):
    assert len(tables["Billing"]) == len(source) == 2200
    for line, r in zip(tables["Billing"], source, strict=True):
        assert line["Segment Key"] == r["segment"]
        variance = (float(r["billed"]) - float(r["expected"])) * int(r["units"])
        equal(line["Billing Variance"], variance)
        equal(line["Line Exposure"], abs(variance))
        equal(line["Flag"], abs(variance) >= 50)
    references = read(project / "outputs/holdout_comparison.csv")
    for r, original in zip(tables["Evaluation"], references, strict=True):
        tp, fp, fn = (int(r[k]) for k in ("True Positives", "False Positives", "Missed Anomalies"))
        equal(tp+fp, r["Review Budget"])
        equal(tp+fn, 102)
        equal(tp/(tp+fp), original["precision"])
        equal(tp/(tp+fn), original["recall"])
        equal(r["Exposure Reviewed"], original["exposure_reviewed"])
    queue = [float(r["AI Score"]) for r in tables["AI Queue"]]
    assert len(queue) == 50 and queue == sorted(queue, reverse=True)


root = Path(sys.argv[1])
for slug, check in {
    "commercial-pricing-analytics": pricing,
    "revenue-operations-intelligence": revenue,
    "contract-analytics-decision-support": contracts,
}.items():
    folder = root / slug
    entry, = folder.glob("*.pbip")
    source = read(folder / "outputs/synthetic_data.csv")
    tables, pages, visuals, links = relations_and_visuals(folder, entry)
    run_sql(folder, source)
    check(folder, tables, source)
    print(f"PASS {slug}: {len(source)} source rows, {pages} pages, {visuals} visuals, {links} relationships")
