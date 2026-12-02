# Revenue Operations Intelligence

**Decision.** Review where revenue forecasts diverge from bookings and decide whether recalibrating stage probabilities helps.

## Power BI report screenshots

Genuine captures from Power BI Desktop using synthetic portfolio data.

### Pipeline and bookings

![pipeline and bookings](screenshots/pipeline-and-bookings.png)

### Forecast validation

![forecast validation](screenshots/forecast-validation.png)

### Stage opportunities

![stage opportunities](screenshots/stage-opportunities.png)

## Method and results

The project uses 1,800 synthetic opportunities. Opportunities join to Stage and Quarter. The holdout forecast fact shares the Quarter dimension and is measured independently of the operational pipeline view. Weighted forecast is opportunity value multiplied by its stage probability. Booked value uses the realised win indicator.

Fit empirical win rates by stage on the training portion of a random split stratified by stage. Compare those estimates with the original stage probabilities on the untouched 35% holdout. Quarterly WAPE sums the absolute forecast errors for the selected quarters and divides by total booked revenue over those quarters.

| Holdout metric | Original stage weights | Training-calibrated weights |
| --- | ---: | ---: |
| WAPE | 6.45% | 7.55% |
| Brier score | 0.190 | 0.191 |

The original weights scored better on both metrics in this synthetic holdout. Q2 was the largest absolute error quarter for the original weights.

## Commercial recommendation and limits

Keep the original weights as a benchmark for this dataset. Review stage exit criteria, verify snapshot integrity and track absolute error alongside signed forecast bias. Recalibration should earn its place on forward-dated validation. This simulation has no historical opportunity snapshots, stage transition timestamps or sales-cycle changes, so it cannot establish live forecast performance, stage-to-stage conversion or future probability drift.

See [analysis.py](analysis.py), [analysis.sql](analysis.sql), [forecast validation](outputs/forecast_validation.csv) and the [portfolio validation record](../VALIDATION.md). AI assisted in report authoring and documentation.
