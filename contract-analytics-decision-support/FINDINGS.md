# Contract analytics and AI decision support

Holdout average precision: rules 1.000; isolation forest 0.952. Prefer the simpler exposure rule unless AI demonstrates incremental value. Route exceptions to a human reviewer; never issue credits automatically. Synthetic labels are generated from billing differences, making rules unusually strong; real data requires contract-effective dates, tolerances and independently adjudicated labels.

![Dashboard](outputs/dashboard.png)

### Recall By Review Budget

|   budget |   Isolation forest |   Rules |
|---------:|-------------------:|--------:|
|       25 |              0.245 |   0.245 |
|       50 |              0.49  |   0.49  |
|      100 |              0.853 |   0.98  |
|      150 |              0.98  |   1     |

### Precision By Review Budget

|   budget |   Isolation forest |   Rules |
|---------:|-------------------:|--------:|
|       25 |              1     |    1    |
|       50 |              1     |    1    |
|      100 |              0.87  |    1    |
|      150 |              0.667 |    0.68 |