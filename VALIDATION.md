# Validation record

## Completed

| Area | Evidence |
| --- | --- |
| Archive and sources | Three editable PBIP projects, portable embedded synthetic datasets, original Python, SQL and analytical CSVs. |
| Independent offline audit | `python tools/audit.py .` passed for 2,400 pricing, 1,800 opportunity and 2,200 billing lines. The audit runs the three original SQL queries through SQLite and matches every grouped output. |
| Model data and relationships | Decoded every embedded table. Checked declared types and verified all six dimension-side keys for uniqueness and matching fact-side references. |
| Visual definitions | Parsed 11 pages and 86 visuals, checked their model field references and layout bounds, and matched all three target drill-through bindings to source visual fields. |
| Pricing metrics | Recalculated baseline line economics, all 20 scenario profits and deltas, and the 15% best worst-case cap from the packaged data. |
| Revenue metrics | Recalculated weighted and booked amounts and both holdout WAPE results. |
| Contract metrics | Recalculated line variance, exposure and flags. Reconciled the eight combinations of budget and method, including false positives and missed anomalies, against the archived holdout results. Checked ranked queue length and score order. |
| Design previews | Created one high-resolution vector layout preview and one static HTML preview per page. The drill-through previews use representative groups. |

The audit independently recalculates the published evidence with standard-library Python and SQLite. The original NumPy, pandas and scikit-learn training workflow is packaged for reproducibility. It was subsequently rerun successfully in the isolated environment described below. The AI metrics and queue reconcile to the existing holdout CSVs.

## Final live Power BI Desktop acceptance (2 December 2026)

Test environment: Power BI Desktop 2.160.1151.0 on Windows. Opened the saved files from the desktop GitHub portfolio folder. All interaction tests below used the live reports with the packaged synthetic data. Filter changes and refreshes were performed in the open sessions without saving the test state to the PBIX files.

| Check | Status | Observed result |
| --- | --- | --- |
| Saved PBIX reopen and page render | **Passed** | All three PBIX files opened without an error. Inspected all 11 pages in Desktop. Their charts, cards, tables and text rendered, including the three detail pages. |
| Pricing profitability slicers | **Passed** | Region = South reduced the chart and table to South. The cards displayed approximately £812K gross profit, 22.3% gross margin and 63 loss-making lines. Profit status = Loss-making restricted the overview to loss lines and showed approximately −£52K gross profit. |
| Pricing scenario slicers | **Passed** | The cap and elasticity controls changed the selected-parameter cards, scenario KPI and regional comparison visuals. Region = South restricted the results to South and reduced the 15% cap / elasticity 4 uplift to about £39K. |
| Pricing drill-through and Back | **Passed** | South opened Regional sales lines with South rows and KPI context. The labelled **← Back** button returned to Profitability and retained South. |
| Revenue pipeline slicers | **Passed** | Stage = Negotiation restricted the stage grid and changed the cards and forecast chart. Adding Quarter = Q2 reduced the chart to Q2 and displayed approximately £8M opportunity value in that combined selection. |
| Revenue forecast validation | **Passed** | All quarters displayed 6.5% weighted and 7.5% calibrated WAPE at the report's one-decimal precision, consistent with the independently calculated 6.45% and 7.55%. Q2 alone changed the chart to Q2 and the displayed WAPE to 16.1% and 13.6%, respectively. |
| Revenue drill-through and Back | **Passed** | Negotiation opened Stage opportunities with Negotiation records and a 72.0% win rate. The labelled Back button returned to Pipeline and bookings with Negotiation still selected. |
| Contract billing segment slicer | **Passed** | Segment A restricted the chart and table to A and showed approximately £48K exposure, 85 flagged lines and an 11.3% flag rate. |
| Contract review budget and method slicers | **Passed** | Selecting 100 restricted the comparison charts and outcomes grid to that budget. Rules showed 100 true positives, 0 false positives, 2 missed anomalies. Isolation Forest showed 87, 13 and 15, respectively. The selected method also restricted both charts. |
| Contract AI queue segment filter | **Passed** | Segment A restricted the queue to A and retained the original rank ordering. The visible sequence skipped ranks belonging to other segments. |
| Contract drill-through and Back | **Passed** | Segment A opened Segment billing lines with A-only source records and 85 flags. The labelled Back button returned to Billing exceptions with Segment A retained. |
| PBIX refresh | **Passed** | Started **Home → Refresh** in each report and observed Power BI processing the embedded tables. The reports returned to populated, responsive canvases. No refresh errors, external source requests or credential prompts appeared. |
| PBIP/PBIX definition comparison | **Passed** | Matched page order, all 86 visual types, positions and model field projections, the three drill-through bindings, and all three Back label and action definitions. The PBIP model definitions contain 13 embedded CSV import partitions. |
| Saved PBIP interaction comparison | **Passed** | All three final PBIP files opened and rendered their overview pages with matching headline KPIs. Repeated the South, Negotiation and Segment A drill-throughs and exercised all three labelled Back buttons. Detail rows, KPIs and navigation agreed with the PBIX versions. |

### Pricing what-if results

Region was set to All for this comparison. Power BI card values are rounded for display.

| Discount cap | Elasticity | Desktop profit change | Independent reference | Status |
| ---: | ---: | ---: | ---: | --- |
| 30% | 0 | (£0) | £0.00 | **Passed** |
| 15% | 0 | £494K | £493,580.41 | **Passed** |
| 15% | 2 | £264K | £263,716.02 | **Passed** |
| 15% | 4 | £84K | £84,255.07 | **Passed** |

The 30% cap case displays parenthesised zero. This is a cosmetic observation at displayed precision. The test did not establish the unrounded sign or precision of the live DAX result. Likewise, the WAPE cards were checked at the precision displayed by Power BI and reconciled to the exact offline figures.

- **Failed:** No failures in the completed checks.
- **Untested:** Every possible combination of slicer values, full precision of DAX output beyond the displayed cards, and a separate PBIP refresh. The live slicer and refresh acceptance matrix was run against the final PBIX files. PBIP live verification covered opening, overview KPIs, and the three drill-through and Back paths.

## Pre-publication audit (2 December 2026)

- Reran `python tools/audit.py .` on the Windows portfolio copy: all three projects passed (6,400 rows, 11 pages, 86 visuals).
- Checked relative README links: no missing targets reported.
- Confirmed all three PBIX files exist and visually inspected all 11 screenshots.
- Initial pattern scan of 168 text files found no matching common API-key patterns, private-key headers, email addresses or absolute Windows user paths. This is not an exhaustive security audit.
- Full dependency-based regeneration passed in an isolated Windows Python 3.14.7 virtual environment. All 19 dependencies installed; `run_all.py` and `tools/audit.py .` completed with exit code 0 (130.32 seconds including installation). All 25 regenerated CSVs matched the original parsed data using pandas frame comparison with dtype checking disabled and relative/absolute tolerances of 1e-8. Byte hashes differed for 24 CSVs; byte-identical reproduction is not claimed. Tested versions are recorded in `requirements-lock.txt`.
- Exclude local Power BI `.pbi` caches, virtual environments and private career preparation materials from public publication.
