# Processed telemetry samples from RCAEval RE2 and RE3

**English** · [简体中文](README.zh-CN.md) · [Data sources](DATA_SOURCES.md) · [Attribution and terms](THIRD_PARTY_NOTICES.md)

These tables show what the EviKAR preview retains from 12 fault-injection experiments. For each subset we sorted incidents by injection time and selected the earliest two. The selection illustrates the data format and missing signals. It does not support a comparison of localization methods.

## Browse the samples

Each folder contains three tab-separated tables. Counts below refer to rows in the extracts. The [incident index](dataset_statistics.tsv) gives the **full counts after windowing** for each incident, before selecting individual observations.

| Suite | System | Folder | Bins | Metric rows | Log rows | Span rows |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| RE2 | Online Boutique | [RE2-OB](RE2-OB/) | 100 | 100 | 100 | 100 |
| RE2 | Sock Shop | [RE2-SS](RE2-SS/) | 100 | 100 | 100 | 0 |
| RE2 | Train Ticket | [RE2-TT](RE2-TT/) | 100 | 100 | 50 | 100 |
| RE3 | Online Boutique | [RE3-OB](RE3-OB/) | 100 | 100 | 100 | 100 |
| RE3 | Sock Shop | [RE3-SS](RE3-SS/) | 100 | 100 | 100 | 0 |
| RE3 | Train Ticket | [RE3-TT](RE3-TT/) | 100 | 100 | 100 | 100 |

## Read one bin

In [RE2-OB](RE2-OB/), filter all three tables to `inject_s = 1705340542`, `window = diagnosis` and `bin = 0`. This covers the first 15 seconds after injection.

| File | What to look for |
| --- | --- |
| [bins.tsv](RE2-OB/bins.tsv) | All 15 metric rows, 1,731 logs and 3,936 spans are counted. |
| [metrics.tsv](RE2-OB/metrics.tsv) | The first metric row has `offset_us = 0` and `frontend_cpu` of about 7.454 in the source units. |
| [events.tsv](RE2-OB/events.tsv) | The first log is at offset 0. The first span finishes 74 microseconds after injection. Both are from `currencyservice`. |

## Fields and sampling

- Join on subset folder, `inject_s` (Unix seconds), `window` and `bin`. Bins are 15 seconds wide. Numbering starts at 0 in each window. The 38 reference bins cover `[-600, -30)` seconds and the 12 diagnosis bins cover `[0, 180)`. The 30 seconds just before injection are excluded.
- `bins.tsv` includes every bin. `start_s` is relative to injection. `metrics`, `logs` and `traces` count retained metric rows, log records (including unusable rows) and completed spans. Zero means no rows in a bin. An empty count means the input was absent. Sock Shop has no traces in these samples. RE2-TT incident `1705918105` lacks logs.
- `metrics.tsv` keeps the first row per bin and three service CPU columns in their original units. A blank CPU value is missing in the source, for example `front-end_cpu` in the first reference bin of `1705600751`.
- `events.tsv` keeps the first log and first completed span per bin when available. `kind` distinguishes `log` and `span`. `service` is the normalized service name. `usable` applies only to logs and `duration_us` only to spans. No text, templates, instance names or trace identifiers are included.
- `offset_us` is relative to injection and uses observation time for metrics and logs, completion time for spans. Equal times retain source row order. An excerpt cannot reconstruct all counts or serve as input to the ranking evaluator.

## Check against the original data

Get the [original case](DATA_SOURCES.md) and use the [public preprocessing tool](https://github.com/Culaccin00/EviKAR/blob/d3c752ed95f700ef4e86057721b12e125fddc25a/preprocess.py) from the repository root. Use a fresh output directory.

```sh
python preprocess.py raw/RE2/RE2-OB/re2ob_productcatalogservice_cpu_1 --subset RE2-OB --out output/check
```

Compare `output/check/RE2-OB-1705340542/bins.csv` with the 50 rows for that incident in `RE2-OB/bins.tsv`, ignoring the extra `inject_s` column. The command produces full local tables. The published extracts retain only the fields and rows described above.
