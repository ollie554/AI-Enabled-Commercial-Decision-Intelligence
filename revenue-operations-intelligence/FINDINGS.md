# Revenue operations intelligence

Holdout weighted absolute revenue error: baseline 6.5%, calibrated 7.5%. Brier scores: baseline 0.190, calibrated 0.191 (lower is better). Use the better validated baseline, review stage conversion and monitor forecast bias. Random holdout is appropriate only for these undated synthetic records; production validation must be chronological with snapshot data.

![Dashboard](outputs/dashboard.png)

### Holdout Revenue Gbp Thousands

| quarter   |   actual |   weighted |   calibrated |
|:----------|---------:|-----------:|-------------:|
| Q1        |  2519.41 |    2518.1  |      2589.04 |
| Q2        |  3590.94 |    3012.12 |      3100.9  |
| Q3        |  2810.6  |    2797.77 |      2878.39 |
| Q4        |  3160.74 |    3347.27 |      3445.3  |

### Stage Conversion

| stage       |   won |   probability |   calibrated_probability |
|:------------|------:|--------------:|-------------------------:|
| Discovery   | 0.148 |          0.15 |                    0.15  |
| Negotiation | 0.708 |          0.7  |                    0.727 |
| Proposal    | 0.388 |          0.4  |                    0.41  |