# Contract Analytics & AI Decision Support

Flagship project in **AI-Enabled Commercial Decision Intelligence**.

**Decision.** Decide whether anomaly detection improves the prioritisation of contract-pricing exceptions within a fixed human review budget.

## Power BI report screenshots

Genuine captures from Power BI Desktop using synthetic portfolio data.

### Billing exceptions

![billing exceptions](screenshots/billing-exceptions.png)

### Review model comparison

![review model comparison](screenshots/review-model-comparison.png)

### Ai review queue

![ai review queue](screenshots/ai-review-queue.png)

### Ai adoption and controls

![ai adoption and controls](screenshots/ai-adoption-and-controls.png)

### Segment billing lines

![segment billing lines](screenshots/segment-billing-lines.png)

## Methodology

- Use 2,200 synthetic billing lines. Compute signed variance as `(billed unit price − expected unit price) × units` and exposure as its absolute value. The operating view flags exposure of £50 or more.
- Evaluate two separate prioritisation methods on a stratified 40% random holdout of 880 records containing 102 injected issues. Fit Isolation Forest on the training split only. Its inputs are expected and billed price, units, variance and exposure. Rank candidates by the negative of its anomaly score.
- Compare ranked absolute exposure and Isolation Forest at equal budgets of 25, 50, 100 and 150 reviews. Precision is confirmed issues divided by lines reviewed. Recall is confirmed issues found divided by the 102 injected issues. Exposure reviewed is the absolute variance inspected, irrespective of adjudication.
- The Power BI model connects the billing fact to Segment. The method comparison and the ranked queue have their own grains and explicitly scoped slicers. The queue is a fixed top-50 holdout snapshot.

## Results and action

| At 100 reviews | Confirmed issues | False positives | Missed anomalies | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| Exposure rules | 100 | 0 | 2 | 100% | 98.0% |
| Isolation Forest | 87 | 13 | 15 | 87% | 85.3% |

Both methods find 50 issues at the 50-line budget. Increasing the rules budget to 150 finds the remaining two issues and introduces 48 false positives across the 150 reviews. All eight comparisons are in [holdout_review_outcomes.csv](outputs/holdout_review_outcomes.csv).

Keep the exposure rule as the operating baseline. Test AI rankings in shadow mode against the same reviewer capacity. Record incremental confirmed exposure, reviewer time, missed-issue cost, override rates and workload. Confirm any benefit with reviewers and Finance before deciding whether to promote the model.

## Trust, governance and limitations

| Operating concern | Proposed control |
| --- | --- |
| Explainability | Show price basis, quantities, direction of variance and source evidence. Anomaly score is a relative ranking signal. Reviewers should record their own reason codes and decisions. |
| Reliability | Evaluate on forward-dated, independently labelled samples. Track false positives, missed issues and review time by segment. Maintain a sample of unflagged lines to estimate misses. |
| Human oversight | A pricing analyst verifies contract-effective dates, amendments and tolerances. A designated Finance or commercial approver owns any credit or contractual adjustment. |
| Governance | Retain the data, score and policy versions, reviewer evidence and approval record. Assign an owner to monitor quality and pause the AI queue when agreed limits are breached. |
| Organisational adoption | Co-design the workflow with pricing and Finance. Train reviewers on overrides and escalation. Consider pilot success in terms of measured workload and confirmed business value. |

The data generator inserts price differences, so exposure is structurally aligned with the synthetic label. Real price differences can result from valid amendments, freight, rounding, rebates or changes in unit of measure. A production evaluation needs independent labels, effective dates, approved tolerances and representative non-error exceptions. Exposure is a gross discrepancy measure. Confirming recoverable value requires commercial review.

## Reproduce and inspect

See [analysis.py](analysis.py), [analysis.sql](analysis.sql), [holdout results](outputs/holdout_comparison.csv) and the [portfolio validation record](../VALIDATION.md). AI assisted with report authoring and documentation. This project illustrates the MBA dissertation theme of business adoption of AI-supported decision-making. It does not make claims about dissertation findings.
