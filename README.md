# AI-Enabled Commercial Decision Intelligence

**Oliver Eve-O’Connor | Commercial analytics, pricing, revenue operations and AI decision support**

Three portfolio projects turn commercial decisions into measurable questions. Each combines reproducible Python and SQL analysis with an editable Power BI report project. All records are synthetic. The work draws on over four years in deal desk, contract operations and pricing management at Medtronic. My MBA in Big Data Analytics dissertation research focused on business adoption of AI-supported decision-making. I have completed all MBA assessments.

| Project | Decision | Evidence |
| --- | --- | --- |
| **[Contract Analytics & AI Decision Support](contract-analytics-decision-support/)** · Flagship | Which pricing exceptions should a human review, and does AI improve the queue? | At 100 reviews, exposure rules found 100 of 102 injected issues. Isolation Forest found 87 and flagged 13 clean lines. |
| [Commercial Pricing & Profitability Analytics](commercial-pricing-analytics/) | Where is margin weakest, and which discount cap merits a controlled pilot? | The 15% cap had the best worst-case profit result across the four tested elasticities. |
| [Revenue Operations Intelligence](revenue-operations-intelligence/) | Does recalibrating stage probabilities improve forecast accuracy? | The original weights had lower quarterly holdout WAPE, 6.45% versus 7.55%. |

## Selected Power BI dashboards

Genuine Power BI Desktop screenshots of synthetic case studies. All 11 report pages are illustrated in the individual project READMEs.

### Contract exception prioritisation

![Review model comparison](contract-analytics-decision-support/screenshots/review-model-comparison.png)

![Billing exceptions](contract-analytics-decision-support/screenshots/billing-exceptions.png)

### Pricing sensitivity

![Discount what-if](commercial-pricing-analytics/screenshots/discount-what-if.png)

### Revenue forecasting

![Forecast validation](revenue-operations-intelligence/screenshots/forecast-validation.png)

## Open the projects

Extract the archive to a short path on Windows. Keep each `.pbip`, `Portfolio.Report` and `Portfolio.SemanticModel` together. Open the `.pbip` in a current Power BI Desktop version and refresh to populate its embedded data if needed.

Native PBIP projects and saved PBIX reports are included. The screenshots show the reports rendered in Power BI Desktop. Read the [validation record](VALIDATION.md) for the scope of technical verification; final reproducibility and saved-file checks are separate from visual inspection.

## Reproduce the analysis

Create a virtual environment, install the dependencies with `python -m pip install -r requirements-lock.txt` (tested on Windows with Python 3.14.7), and run `python run_all.py` from the repository root. The broader dependency ranges are retained in `requirements.txt`. The three project scripts generate deterministic data and run their local SQLite queries. `advanced.py` reproduces the sensitivity, forecast holdout and review-model comparisons. `python tools/audit.py .` independently reconciles key outputs and checks project definitions.

The existing analysis CSVs are included so the evidence is inspectable without running Python. To regenerate model data and report definitions after rebuilding the analytical outputs, run the builder with `PORTFOLIO_INPUT` and `PORTFOLIO_OUTPUT` set to the repository root. Run `python tools/preview.py .` to rebuild the static previews.

AI assisted with Power BI project authoring, validation scripts, visual previews and drafting. The evidence is reproducible from the packaged code and data. The projects make no claims about Medtronic’s data or performance. The flagship applies the dissertation’s research theme to a new synthetic case. No dissertation results are cited.
