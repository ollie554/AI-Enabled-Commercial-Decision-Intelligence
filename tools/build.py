import base64
import csv
import json
import math
from pathlib import Path
import shutil
import sqlite3
import uuid
import zlib
import os

ROOT = Path(__file__).resolve().parent
PORTFOLIO = Path(os.environ.get("PORTFOLIO_INPUT", ROOT / "portfolio")).resolve()
OUT = Path(os.environ.get("PORTFOLIO_OUTPUT", ROOT / "release")).resolve()
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/"
GBP = "£#,0; (£#,0); £0"
PCT = "0.0%"
INT = "#,0"


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def rows(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def field(table, name, kind="Column"):
    return {kind: {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}}


def literal(value):
    return {"expr": {"Literal": {"Value": value}}}


def colour(hex_code):
    return {"solid": {"color": literal(f"'{hex_code}'")}}


def properties(**values):
    return [{"properties": values}]


class Project:
    def __init__(self, slug, title, fact, columns, dimension_sources):
        self.source = PORTFOLIO / slug
        self.root = OUT / slug
        self.root.mkdir(parents=True, exist_ok=True)
        if self.source != self.root:
            shutil.copytree(self.source, self.root, dirs_exist_ok=True)
        self.report = self.root / "Portfolio.Report"
        self.semantic = self.root / "Portfolio.SemanticModel"
        self.defn = self.report / "definition"
        self.title = title
        self.fact = fact
        self.tables = {}
        self.links = []
        self.pages = []
        self.refs = set()
        self.source_rows = rows(self.source / "outputs/synthetic_data.csv")
        data = [[index, *(r[key] for key in columns)] for index, r in enumerate(self.source_rows, 1)]
        hidden = {columns[key][0] for key in dimension_sources}
        self.table(fact, [("Line ID", "int64"), *columns.values()], data, hidden)
        for key, (table, label) in dimension_sources.items():
            self.table(table, [(label, "string")], [[v] for v in sorted({r[key] for r in self.source_rows})])
            self.links.append(dict(name=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{title}/{table}")),
                                   fromTable=fact, fromColumn=columns[key][0],
                                   toTable=table, toColumn=label))

    def table(self, name, columns, data, hidden=()):
        import io
        stream = io.StringIO(newline="")
        csv.writer(stream, lineterminator="\n").writerows([[c for c, _ in columns], *data])
        compressor = zlib.compressobj(9, wbits=-15)
        raw = stream.getvalue().encode("utf-8")
        payload = base64.b64encode(compressor.compress(raw) + compressor.flush()).decode()
        chunks = ['"' + payload[i:i+16000] + '"' for i in range(0, len(payload), 16000)]
        types = {"int64": "Int64.Type", "string": "type text", "double": "type number"}
        mapping = ", ".join('{"' + col + '", ' + types[dtype] + '}' for col, dtype in columns)
        m = ["let", "    Encoded = Text.Combine({", "        " + ",\n        ".join(chunks),
             '    }),', '    Content = Binary.Decompress(Binary.FromText(Encoded, BinaryEncoding.Base64), Compression.Deflate),',
             '    Header = Table.PromoteHeaders(Csv.Document(Content, [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]), [PromoteAllScalars=true]),',
             '    Typed = Table.TransformColumnTypes(Header, {' + mapping + '}, "en-GB")',
             "in", "    Typed"]
        assert zlib.decompress(base64.b64decode(payload), -15) == raw
        self.tables[name] = dict(name=name, columns=[
            dict(name=col, sourceColumn=col, dataType=dtype, summarizeBy="none",
                 **({"isHidden": True} if col in hidden else {}))
            for col, dtype in columns], partitions=[dict(name=name, mode="import", source=dict(type="m", expression=m))])

    def measures(self, definitions):
        self.tables[self.fact]["measures"] = [
            dict(name=name, expression=expression, formatString=fmt)
            for name, expression, fmt in definitions]

    def col(self, table, name):
        return table, name, "Column"

    def metric(self, name):
        return self.fact, name, "Measure"

    def page(self, name, subtitle, drill=None):
        key = uuid.uuid5(uuid.NAMESPACE_URL, f"{self.title}/page/{name}").hex[:20]
        self.pages.append(key)
        self.page_path = self.defn / "pages" / key
        self.index = 0
        self.positions = []
        page = dict(name=key, displayName=name, displayOption="FitToPage", height=720, width=1280,
                    objects={"background": properties(color=colour("#EEF3F8"), transparency=literal("0D"))})
        if drill:
            expr = field(*drill)
            filter_id = "Filter" + uuid.uuid5(uuid.NAMESPACE_URL, self.title + name).hex[:24]
            page.update(visibility="HiddenInViewMode",
                        filterConfig={"filters": [dict(name=filter_id, field=expr, type="Categorical", howCreated="Drillthrough")]},
                        pageBinding=dict(name="Pod", type="Drillthrough",
                                         parameters=[dict(name="Param_" + filter_id, boundFilter=filter_id, fieldExpr=expr)]))
        self.definition(self.page_path / "page.json", "page", "2.1.0", page)
        self.label(name, self.title + "  |  " + subtitle, (24, 18, 1232 if not drill else 1062, 76))
        if drill:
            self.visual("actionButton", (1100, 29, 156, 48), objects={
                "text": properties(show=literal("true"), text=literal("'Back'")),
            }, container={"visualLink": properties(show=literal("true"), type=literal("'Back'"))})

    def definition(self, path, kind, version, value):
        write(path, {"$schema": SCHEMA + f"item/report/definition/{kind}/{version}/schema.json", **value})

    def visual(self, visual_type, box, roles=None, title=None, objects=None, container=None, sort=None):
        x, y, width, height = box
        assert 0 <= x < x + width <= 1280 and 0 <= y < y + height <= 720
        for px, py, pw, ph in self.positions:
            assert x + width <= px or px + pw <= x or y + height <= py or py + ph <= y, (self.title, box)
        self.positions.append(box)
        self.index += 1
        order = self.index * 1000
        key = uuid.uuid5(uuid.NAMESPACE_URL, f"{self.title}/{self.pages[-1]}/{self.index}").hex[:20]
        visual = {"visualType": visual_type, "drillFilterOtherVisuals": True}
        if roles:
            query = {}
            for role, fields in roles.items():
                projections = []
                for table, name, kind in fields:
                    self.refs.add((table, name, kind))
                    projections.append(dict(field=field(table, name, kind), queryRef=f"{table}.{name}", nativeQueryRef=name))
                query[role] = {"projections": projections}
            visual["query"] = {"queryState": query}
            if sort:
                visual["query"]["sortDefinition"] = {"sort": [{"field": field(*sort), "direction": "Ascending"}]}
        if objects:
            visual["objects"] = objects
        chrome = dict(container or {})
        if title:
            chrome["title"] = properties(show=literal("true"), text=literal(f"'{title}'"),
                                         fontColor=colour("#152F47"), fontSize=literal("13D"))
        chrome.setdefault("background", properties(show=literal("true"), color=colour("#FFFFFF"), transparency=literal("0D")))
        visual["visualContainerObjects"] = chrome
        self.definition(self.page_path / "visuals" / key / "visual.json", "visualContainer", "2.9.0",
                        dict(name=key, position=dict(x=x, y=y, width=width, height=height, z=order, tabOrder=order), visual=visual))

    def label(self, title, subtitle, box):
        paragraphs = [{"textRuns": [{"value": value, "textStyle": {
            "fontFamily": "Segoe UI", "fontSize": size, "color": "#FFFFFF", "fontWeight": weight}}]}
            for value, size, weight in [(title, "24pt", "bold"), (subtitle, "11pt", "normal")]]
        self.visual("textbox", box, objects={"general": properties(paragraphs=paragraphs)},
                    container={"background": properties(show=literal("true"), color=colour("#102940"), transparency=literal("0D"))})

    def note(self, heading, body, box):
        paragraphs = [{"textRuns": [{"value": line, "textStyle": {
            "fontFamily": "Segoe UI", "fontSize": size, "fontWeight": weight, "color": colour_value}}]}
            for line, size, weight, colour_value in [
                (heading, "13pt", "bold", "#116973"), (body, "11pt", "normal", "#152F47")]]
        self.visual("textbox", box, objects={"general": properties(paragraphs=paragraphs)})

    def slicer(self, ref, x, title, single=False, width=228):
        settings = {"data": properties(mode=literal("'Dropdown'")),
                    "header": properties(show=literal("true"), text=literal(f"'{title}'"))}
        if single:
            settings["selection"] = properties(singleSelect=literal("true"))
        self.visual("slicer", (x, 110, width, 84), {"Values": [ref]}, objects=settings)

    def cards(self, names, y=210):
        width = (1232 - (len(names) - 1) * 16) // len(names)
        for index, name in enumerate(names):
            self.visual("cardVisual", (24 + index * (width + 16), y, width, 105),
                        {"Data": [self.metric(name)]})

    def chart(self, title, category, measures, box, series=None, kind="clusteredColumnChart"):
        roles = {"Category": [category], "Y": [self.metric(m) for m in measures]}
        if series:
            roles["Series"] = [series]
        self.visual(kind, box, roles, title, {"dataPoint": properties(defaultColor=colour("#137E89"))} if len(measures) == 1 and not series else None)

    def grid(self, title, fields, box, sort=None):
        self.visual("tableEx", box, {"Values": fields}, title,
                    {"columnHeaders": properties(autoSizeColumnWidth=literal("true"), columnAdjustment=literal("'growToFit'"))},
                    sort=sort)

    def detail(self, label, dimension, fields, metrics):
        self.page(label, "Synthetic data • detail for the selected group", drill=dimension)
        self.cards(metrics, y=110)
        self.grid("Source records", fields, (24, 231, 1232, 465))

    def finish(self):
        for table, name, kind in self.refs:
            items = self.tables[table]["measures" if kind == "Measure" else "columns"]
            assert name in {i["name"] for i in items}, (table, name)
        def versions(kind, version):
            return {"$schema": SCHEMA + f"{kind}/schema.json", "version": version}
        write(self.root / f"{self.title}.pbip", {
            **versions("pbip/pbipProperties/1.0.0", "1.0"),
            "artifacts": [{"report": {"path": self.report.name}}], "settings": {"enableAutoRecovery": True}})
        write(self.report / "definition.pbir", {
            **versions("item/report/definitionProperties/2.0.0", "4.0"),
            "datasetReference": {"byPath": {"path": "../" + self.semantic.name}}})
        write(self.semantic / "definition.pbism", {
            **versions("item/semanticModel/definitionProperties/1.0.0", "4.0"), "settings": {}})
        write(self.semantic / "model.bim", dict(name=self.title, compatibilityLevel=1604, model=dict(
            culture="en-GB", sourceQueryCulture="en-GB", defaultPowerBIDataSourceVersion="powerBI_V3",
            tables=list(self.tables.values()), relationships=self.links, annotations=[
                {"name": "PBI_QueryOrder", "value": json.dumps(list(self.tables))},
                {"name": "__PBI_TimeIntelligenceEnabled", "value": "0"}])))
        self.definition(self.defn / "report.json", "report", "3.0.0", {"themeCollection": {}})
        self.definition(self.defn / "version.json", "versionMetadata", "1.0.0", {"version": "2.0.0"})
        self.definition(self.defn / "pages/pages.json", "pagesMetadata", "1.0.0",
                        {"pageOrder": self.pages, "activePageName": self.pages[0]})
        print(self.title, len(self.source_rows), "source rows,", len(self.pages), "pages")

    def validate_sql(self, keys, columns):
        with sqlite3.connect(":memory:") as db:
            db.execute("CREATE TABLE records (" + ",".join(k + (" TEXT" if k in columns else " REAL") for k in keys) + ")")
            db.executemany("INSERT INTO records VALUES (" + ",".join("?" for _ in keys) + ")",
                           [tuple(row[key] for key in keys) for row in self.source_rows])
            result = db.execute((self.source / "analysis.sql").read_text()).fetchall()
        reference = {next(iter(r.values())): list(r.values())[1:] for r in rows(self.source / "outputs/sql_summary.csv")}
        for group, *values in result:
            assert all(math.isclose(x, float(y), abs_tol=1e-7) for x, y in zip(values, reference[group], strict=True))
        assert set(g for g, *_ in result) == reference.keys()
        return result


def pricing():
    columns = dict(region=("Region Key", "string"), units=("Units", "int64"), list_price=("List Unit Price", "double"),
                   unit_cost=("Unit Cost", "double"), discount=("Discount", "double"),
                   revenue=("Line Revenue", "double"), profit=("Line Profit", "double"))
    p = Project("commercial-pricing-analytics", "Commercial Pricing & Profitability Analytics", "Sales", columns,
                {"region": ("Region", "Region")})
    p.table("Discount Policy", [("Cap", "double")], [[v] for v in (.10, .15, .20, .25, .30)])
    p.tables["Discount Policy"]["columns"][0]["formatString"] = PCT
    p.table("Demand Response", [("Elasticity", "int64")], [[v] for v in (0, 1, 2, 4)])
    p.table("Profitability", [("Profit Status", "string")], [["Loss-making"], ["Break-even or profitable"]])
    sales = p.tables["Sales"]
    # Use the original line profit to classify each source record.
    sales["columns"].append(dict(type="calculated", name="Profit Status Key", dataType="string",
                                 expression='IF ( Sales[Line Profit] < 0, "Loss-making", "Break-even or profitable" )',
                                 isHidden=True))
    p.links.append(dict(name=str(uuid.uuid5(uuid.NAMESPACE_URL, "pricing-profit-status")),
                        fromTable="Sales", fromColumn="Profit Status Key", toTable="Profitability", toColumn="Profit Status"))
    for c in sales["columns"]:
        if c["name"] in ("List Unit Price", "Unit Cost", "Line Revenue", "Line Profit"):
            c["formatString"] = "£#,0.00; (£#,0.00); £0.00"
        if c["name"] == "Discount":
            c["formatString"] = PCT
    scenario_expression = [
        "VAR Cap = [Selected Cap]",
        "VAR Elasticity = [Selected Elasticity]",
        "RETURN SUMX ( Sales,",
        "    VAR OldPrice = Sales[List Unit Price] * ( 1 - Sales[Discount] )",
        "    VAR NewPrice = Sales[List Unit Price] * ( 1 - MIN ( Cap, Sales[Discount] ) )",
        "    VAR NewUnits = Sales[Units] * POWER ( DIVIDE ( NewPrice, OldPrice, 1 ), -Elasticity )",
        "    RETURN NewUnits * ( NewPrice - Sales[Unit Cost] )",
        ")"]
    p.measures([
        ("Net Revenue", "SUM ( Sales[Line Revenue] )", GBP),
        ("Gross Profit", "SUM ( Sales[Line Profit] )", GBP),
        ("Gross Margin", "DIVIDE ( [Gross Profit], [Net Revenue] )", PCT),
        ("Loss-making Lines", "COALESCE ( COUNTROWS ( FILTER ( Sales, Sales[Line Profit] < 0 ) ), 0 )", INT),
        ("Lost Gross Profit", "CALCULATE ( [Gross Profit], KEEPFILTERS ( Sales[Line Profit] < 0 ) )", GBP),
        ("Selected Cap", "SELECTEDVALUE ( 'Discount Policy'[Cap], 0.30 )", PCT),
        ("Selected Elasticity", "SELECTEDVALUE ( 'Demand Response'[Elasticity], 0 )", INT),
        ("Scenario Gross Profit", scenario_expression, GBP),
        ("Profit Change", "[Scenario Gross Profit] - [Gross Profit]", GBP),
    ])
    region = p.col("Region", "Region")
    status = p.col("Profitability", "Profit Status")
    p.page("Profitability", "Commercial performance by region • synthetic portfolio data • GBP")
    p.slicer(region, 24, "Region")
    p.slicer(status, 268, "Profit status")
    p.note("Commercial action", "Investigate South’s 22.3% baseline margin and use the region grid to identify loss-making lines.", (560,110,696,84))
    p.cards(["Net Revenue", "Gross Profit", "Gross Margin", "Loss-making Lines"])
    p.chart("Net revenue and gross profit by region", region, ["Net Revenue", "Gross Profit"], (24,331,730,365))
    p.grid("Right-click a region to drill through to sales lines", [region, *map(p.metric, ["Gross Margin", "Lost Gross Profit", "Loss-making Lines"])], (770,331,486,365))
    p.page("Discount what-if", "Change the discount cap and demand elasticity • sensitivity analysis")
    p.slicer(region, 24, "Region")
    p.slicer(p.col("Discount Policy", "Cap"), 268, "Discount cap • default 30%", True)
    p.slicer(p.col("Demand Response", "Elasticity"), 512, "Elasticity • default 0", True)
    p.note("Pilot policy", "The 15% cap has the best worst-case result in the four tested demand scenarios.", (780,110,476,84))
    p.cards(["Selected Cap", "Selected Elasticity", "Scenario Gross Profit", "Profit Change"])
    p.chart("Baseline and scenario gross profit", region, ["Gross Profit", "Scenario Gross Profit"], (24,331,730,365))
    p.chart("Gross profit change by region", region, ["Profit Change"], (770,331,486,365))
    p.detail("Regional sales lines", region, [region, *[p.col("Sales", name) for name in
             ["Line ID", "Units", "List Unit Price", "Unit Cost", "Discount", "Line Revenue", "Line Profit"]]],
             ["Net Revenue", "Gross Profit", "Gross Margin", "Loss-making Lines"])
    p.validate_sql(columns, {"region"})
    for ref in rows(p.source / "outputs/elasticity_scenarios.csv"):
        cap, elasticity = float(ref["cap"]), float(ref["elasticity"])
        def model(row):
            old = float(row["list_price"]) * (1 - float(row["discount"]))
            new = float(row["list_price"]) * (1 - min(cap, float(row["discount"])))
            return int(row["units"]) * (new / old) ** -elasticity * (new - float(row["unit_cost"]))
        value = sum(map(model, p.source_rows))
        assert math.isclose(value, float(ref["profit"]), abs_tol=1e-6)
    p.finish()


def revenue():
    columns = dict(stage=("Stage Key", "string"), quarter=("Quarter Key", "string"),
                   amount=("Opportunity Value", "int64"), probability=("Stage Probability", "double"),
                   weighted=("Weighted Value", "double"), won=("Won", "int64"), actual=("Booked Value", "int64"))
    p = Project("revenue-operations-intelligence", "Revenue Operations Intelligence", "Opportunities", columns,
                {"stage": ("Stage", "Stage"), "quarter": ("Quarter", "Quarter")})
    source = p.source / "outputs"
    q_data = rows(source / "holdout_revenue_gbp_thousands.csv")
    p.table("Forecast Holdout", [("Quarter Key", "string"), ("Actual GBP", "double"), ("Weighted GBP", "double"),
                                  ("Calibrated GBP", "double")],
            [[r["quarter"], *[1000 * float(r[k]) for k in ("actual", "weighted", "calibrated")]] for r in q_data], ["Quarter Key"])
    p.links.append(dict(name=str(uuid.uuid5(uuid.NAMESPACE_URL, "forecast-quarter")), fromTable="Forecast Holdout",
                        fromColumn="Quarter Key", toTable="Quarter", toColumn="Quarter"))
    p.measures([
        ("Opportunity Value", "SUM ( Opportunities[Opportunity Value] )", GBP),
        ("Weighted Forecast", "SUM ( Opportunities[Weighted Value] )", GBP),
        ("Booked Revenue", "SUM ( Opportunities[Booked Value] )", GBP),
        ("Win Rate", "DIVIDE ( SUM ( Opportunities[Won] ), COUNTROWS ( Opportunities ) )", PCT),
        ("Holdout Actual", "SUM ( 'Forecast Holdout'[Actual GBP] )", GBP),
        ("Holdout Weighted", "SUM ( 'Forecast Holdout'[Weighted GBP] )", GBP),
        ("Holdout Calibrated", "SUM ( 'Forecast Holdout'[Calibrated GBP] )", GBP),
        ("Weighted Forecast WAPE", "DIVIDE ( SUMX ( 'Forecast Holdout', ABS ( 'Forecast Holdout'[Weighted GBP] - 'Forecast Holdout'[Actual GBP] ) ), [Holdout Actual] )", PCT),
        ("Calibrated Forecast WAPE", "DIVIDE ( SUMX ( 'Forecast Holdout', ABS ( 'Forecast Holdout'[Calibrated GBP] - 'Forecast Holdout'[Actual GBP] ) ), [Holdout Actual] )", PCT),
    ])
    stage, quarter = p.col("Stage", "Stage"), p.col("Quarter", "Quarter")
    p.page("Pipeline and bookings", "Opportunity value, forecast and actual bookings • synthetic portfolio data • GBP")
    p.slicer(quarter, 24, "Quarter")
    p.slicer(stage, 268, "Stage")
    p.note("Forecast review", "Investigate the baseline Q2 underforecast. Check stage definitions and snapshot timing before recalibrating.", (560,110,696,84))
    p.cards(["Opportunity Value", "Weighted Forecast", "Booked Revenue", "Win Rate"])
    p.chart("Forecast and booked revenue by quarter", quarter, ["Weighted Forecast", "Booked Revenue"], (24,331,714,365))
    p.grid("Right-click a stage to drill through to opportunities", [stage, p.metric("Opportunity Value"), p.metric("Win Rate")], (754,331,502,365))
    p.page("Forecast validation", "Random holdout • weighted stage probabilities vs training-calibrated probabilities")
    p.slicer(quarter, 24, "Holdout quarter")
    p.note("Forecast decision", "Across all holdout quarters, the original stage weights had lower WAPE. Track error and bias on dated snapshots.", (268,110,988,84))
    p.cards(["Holdout Actual", "Weighted Forecast WAPE", "Calibrated Forecast WAPE"])
    p.chart("Quarterly holdout revenue comparison", quarter, ["Holdout Actual", "Holdout Weighted", "Holdout Calibrated"], (24,331,1232,365))
    p.detail("Stage opportunities", stage, [stage, quarter, *[p.col("Opportunities", c) for c in
             ["Line ID", "Opportunity Value", "Stage Probability", "Weighted Value", "Won", "Booked Value"]]],
             ["Opportunity Value", "Weighted Forecast", "Booked Revenue", "Win Rate"])
    p.validate_sql(columns, {"stage", "quarter"})
    errors = {r[""]: float(r["weighted_absolute_error"]) for r in rows(source / "forecast_validation.csv")}
    for key in ("weighted", "calibrated"):
        wape = sum(abs(float(r[key])-float(r["actual"])) for r in q_data) / sum(float(r["actual"]) for r in q_data)
        assert math.isclose(wape, errors[key])
    p.finish()


def contracts():
    columns = dict(segment=("Segment Key", "string"), expected=("Expected Unit Price", "double"),
                   billed=("Billed Unit Price", "double"), units=("Units", "int64"), injected_issue=("Injected Issue", "int64"),
                   variance=("Billing Variance", "double"), exposure=("Line Exposure", "double"), flag=("Flag", "int64"))
    p = Project("contract-analytics-decision-support", "Contract Analytics & AI Decision Support", "Billing", columns,
                {"segment": ("Segment", "Segment")})
    source = p.source / "outputs"
    methods = rows(source / "holdout_comparison.csv")
    evaluation = []
    positive_counts = set()
    for row in methods:
        budget = int(row["budget"])
        tp = round(budget * float(row["precision"]))
        positive = round(tp / float(row["recall"]))
        positive_counts.add(positive)
        assert math.isclose(tp / budget, float(row["precision"]))
        assert math.isclose(tp / positive, float(row["recall"]))
        evaluation.append([budget, row["method"], row["precision"], row["recall"],
                           row["exposure_reviewed"], tp, budget - tp, positive - tp])
    assert positive_counts == {102}
    eval_columns = [("Review Budget", "int64"), ("Method", "string"), ("Precision", "double"),
                    ("Recall", "double"), ("Exposure Reviewed", "double"),
                    ("True Positives", "int64"), ("False Positives", "int64"), ("Missed Anomalies", "int64")]
    p.table("Evaluation", eval_columns, evaluation)
    with (p.root / "outputs" / "holdout_review_outcomes.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows([[c for c, _ in eval_columns], *evaluation])
    queue = rows(source / "ai_review_queue.csv")
    p.table("AI Queue", [("Rank", "int64"), ("Segment", "string"), ("Expected Price", "double"), ("Billed Price", "double"),
                         ("Units", "int64"), ("Variance", "double"), ("Exposure", "double"), ("AI Score", "double")],
            [[i, *(r[k] for k in ("segment", "expected", "billed", "units", "variance", "exposure", "ai_score"))]
             for i, r in enumerate(queue, 1)])
    for c in p.tables["AI Queue"]["columns"] + p.tables["Billing"]["columns"]:
        if c["name"] == "AI Score":
            c["formatString"] = "0.0000"
        if c["name"] in {"Expected Price", "Billed Price", "Variance", "Exposure", "Expected Unit Price",
                          "Billed Unit Price", "Billing Variance", "Line Exposure"}:
            c["formatString"] = "£#,0.00; (£#,0.00); £0.00"
    p.measures([
        ("Exposure", "SUM ( Billing[Line Exposure] )", GBP),
        ("Net Billing Variance", "SUM ( Billing[Billing Variance] )", GBP),
        ("Flagged Lines", "SUM ( Billing[Flag] )", INT),
        ("Flag Rate", "DIVIDE ( [Flagged Lines], COUNTROWS ( Billing ) )", PCT),
        ("Precision", "SELECTEDVALUE ( Evaluation[Precision] )", PCT),
        ("Recall", "SELECTEDVALUE ( Evaluation[Recall] )", PCT),
        ("Exposure Reviewed", "SELECTEDVALUE ( Evaluation[Exposure Reviewed] )", GBP),
        ("True Positives", "SELECTEDVALUE ( Evaluation[True Positives] )", INT),
        ("False Positives", "SELECTEDVALUE ( Evaluation[False Positives] )", INT),
        ("Missed Anomalies", "SELECTEDVALUE ( Evaluation[Missed Anomalies] )", INT),
    ])
    segment = p.col("Segment", "Segment")
    budget, method = p.col("Evaluation", "Review Budget"), p.col("Evaluation", "Method")
    p.page("Billing exceptions", "Billed vs expected prices • synthetic portfolio data • GBP")
    p.slicer(segment, 24, "Segment")
    p.note("Exception control", "Review the source price, billing basis and signed variance before approving any commercial adjustment.", (268,110,988,84))
    p.cards(["Exposure", "Net Billing Variance", "Flagged Lines", "Flag Rate"])
    p.chart("Billing exposure by segment", segment, ["Exposure"], (24,331,714,365))
    p.grid("Right-click a segment to drill through to billing lines",
           [segment, *map(p.metric, ["Net Billing Variance", "Flagged Lines", "Flag Rate"])], (754,331,502,365))
    p.page("Review model comparison", "Exposure rules vs Isolation Forest • labelled test holdout • human review")
    p.slicer(budget, 24, "Review budget")
    p.slicer(method, 268, "Review method")
    p.note("Decision at 100 reviews", "Rules: 0 false positives and 2 missed anomalies. Isolation Forest: 13 false positives and 15 missed anomalies.", (512,110,744,84))
    p.chart("Precision by review budget", budget, ["Precision"], (24,210,608,244), method, "lineChart")
    p.chart("Recall by review budget", budget, ["Recall"], (648,210,608,244), method, "lineChart")
    p.grid("Holdout outcomes by method and budget",
           [budget, method, *map(p.metric, ["True Positives", "False Positives", "Missed Anomalies", "Exposure Reviewed"])],
           (24,470,1232,226))
    p.page("AI review queue", "Top 50 holdout lines ranked by Isolation Forest • investigate before acting")
    p.slicer(p.col("AI Queue", "Segment"), 24, "Segment")
    p.note("How to explain a review", "Compare billed and expected unit prices, units and signed variance. The AI score ranks unusual records. It is not a probability.", (268,110,988,84))
    p.grid("Review candidates", [p.col("AI Queue", c["name"]) for c in p.tables["AI Queue"]["columns"]],
           (24,210,1232,486), sort=p.col("AI Queue", "Rank"))
    p.page("AI adoption and controls", "FLAGSHIP  •  Decision ownership, controls and evidence required for adoption")
    p.note("Decision and business value",
           "Keep exposure rules as the baseline. Test AI in shadow mode. Measure incremental confirmed exposure, review time, and cost of missed anomalies before switching.", (24,112,608,171))
    p.note("Transparency and trust",
           "Show expected price, billed price, units, signed variance and source references. Explain why a line entered the queue and label the anomaly score as a ranking signal.", (648,112,608,171))
    p.note("Human oversight and audit",
           "An analyst checks contract-effective dates, amendments and tolerances. A designated approver authorises adjustments. Record evidence, disposition, overrides and approval.", (24,299,608,171))
    p.note("Reliability and limitations",
           "Injected anomalies are generated through billing differences, which favours the exposure rule. Use independently adjudicated labels, temporal validation and segment-level checks.", (648,299,608,171))
    p.note("Adoption and escalation",
           "Agree review budgets and escalation thresholds with pricing and finance. Train reviewers on reason codes. Monitor false positives, missed anomalies, overrides and review time.", (24,486,608,210))
    p.note("Release and rollback",
           "Record model, data and policy versions. Advance only after a controlled pilot meets agreed gates. Pause the AI queue when quality, drift or workload triggers a review.", (648,486,608,210))
    p.detail("Segment billing lines", segment, [segment, *[p.col("Billing", c) for c in
             ["Line ID", "Expected Unit Price", "Billed Unit Price", "Units", "Billing Variance", "Line Exposure", "Flag"]]],
             ["Exposure", "Net Billing Variance", "Flagged Lines", "Flag Rate"])
    p.validate_sql(columns, {"segment"})
    assert len({(r["budget"], r["method"]) for r in methods}) == len(methods)
    assert len(queue) == 50 and [float(r["ai_score"]) for r in queue] == sorted((float(r["ai_score"]) for r in queue), reverse=True)
    p.finish()


if __name__ == "__main__":
    pricing()
    revenue()
    contracts()
