# Five-fold counts

**English** · [简体中文](README.zh-CN.md) · [Project](../README.md)

[fold_counts.tsv](fold_counts.tsv) has one row per dataset, system and test fold. OB, SS and TT denote Online Boutique, Sock Shop and Train Ticket. Read the fold sizes from left to right in test order.

| Dataset | System | Incidents | Collection groups | Test sizes, folds 1–5 |
| --- | --- | ---: | ---: | --- |
| RE2 | OB | 90 | 30 | 18, 18, 18, 18, 18 |
| RE2 | SS | 90 | 30 | 18, 18, 18, 18, 18 |
| RE2 | TT | 90 | 30 | 18, 18, 18, 18, 18 |
| RE3 | OB | 30 | 10 | 6, 6, 6, 6, 6 |
| RE3 | SS | 30 | 9 | 7, 7, 4, 6, 6 |
| RE3 | TT | 30 | 8 | 6, 7, 7, 4, 6 |

For test fold `i`, the next fold supplies the validation set, wrapping from 5 to 1. The other three folds supply training data. `train`, `validation` and `test` count incidents. `test_groups` counts collection groups held out in that round. To obtain the incident count, sum only the test column across the five rows for one system and dataset.

The [results check](../evaluation/README.md) tests these counts against the study design and rank totals. Group membership and individual fold assignments are not included. The totals alone cannot establish that every incident was tested exactly once or that groups were kept intact.
