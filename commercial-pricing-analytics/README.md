# Commercial Pricing & Profitability Analytics

**Decision.** Identify where margin warrants investigation and which discount policy merits a controlled pilot.

## Power BI report screenshots

Genuine captures from Power BI Desktop using synthetic portfolio data.

### Profitability

![profitability](screenshots/profitability.png)

### Discount what if

![discount what if](screenshots/discount-what-if.png)

### Regional sales lines

![regional sales lines](screenshots/regional-sales-lines.png)

## Method and results

The project uses 2,400 synthetic sales lines. The Sales fact relates to Region and Profitability dimensions. Report measures calculate net revenue, gross profit, weighted gross margin and loss-making lines. Margin is total profit divided by total revenue. The two what-if controls use disconnected parameter tables for the discount cap and demand elasticity.

Baseline net revenue is approximately £10.96m and gross profit is £2.59m. The South has the lowest baseline regional margin at 22.35%. Detailed drill-through surfaces price, cost, units and discount for investigation.

| Scenario | Modelled gross profit uplift |
| --- | ---: |
| 15% cap, elasticity 0 | £493,580 |
| 15% cap, elasticity 4 | £84,255 |
| 30% cap, elasticity 0 | £0 |

Cap the discount only where the original discount exceeds the selected cap. Model demand as original units × (new net unit price / old net unit price)^(-elasticity). Compare five caps and four assumed elasticities. The 15% cap delivers the highest minimum gross profit uplift across those four assumptions.

## Commercial recommendation and limits

Investigate the regional loss lines first, then pilot a tighter cap with comparable customer cohorts. Track realised margin, volume, retention and exception approvals. The elasticity inputs are sensitivity assumptions. The synthetic data has no dates, product identifiers, customer cohorts or repeated price experiments. A real deployment would also need contract constraints and a way to separate changes in mix from the effect of price.

The [Python](analysis.py), [SQL](analysis.sql), [scenario evidence](outputs/elasticity_scenarios.csv) and [validation record](../VALIDATION.md) accompany the editable project. AI assisted in report authoring and documentation.
