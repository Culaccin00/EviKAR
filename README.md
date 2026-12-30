# EviKAR

[![Tests](https://github.com/Culaccin00/EviKAR/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Culaccin00/EviKAR/actions/workflows/tests.yml)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)
[![RCAEval RE2 and RE3](https://img.shields.io/badge/RCAEval-RE2%20%7C%20RE3-566479)](https://github.com/phamquiluan/RCAEval)

**English** · [简体中文](README.zh-CN.md)

## Overview

A slow downstream service can make several callers appear slow at once. When their latency spikes coincide, which service should an operator investigate first?

**EviKAR (Evidence-linked Knowledge-Assisted Ranking)** is a research project on service-level root cause localization in microservice systems. We study how past incidents can help operators interpret current metrics, logs and traces to distinguish the faulty service from other affected services.

## Check the reported results

EviKAR ranked the root cause first in 257 of 270 RE2 incidents and 87 of 90 RE3 incidents. Each metric below is the unweighted mean of the three system scores for that dataset.

| Dataset | Top-1 hits | AC@1 | AC@3 | AC@5 | Avg@5 | MRR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| RE2 | 257/270 | 0.952 | 0.985 | 0.993 | 0.976 | 0.968 |
| RE3 | 87/90 | 0.967 | 0.989 | 1.000 | 0.989 | 0.981 |

Run this command from the repository root with Python 3.10 or later. It needs only the standard library and does not download any data.

```sh
python evaluation/verify_results.py
```

The script reads the [rank counts by system](evaluation/rank_counts.tsv), checks the [five-fold totals](splits/fold_counts.tsv) and compares all ten recomputed metrics with the [reported values](evaluation/overall_metrics.tsv). It does not run the localization model. See [how the check works](evaluation/README.md).

## Data and evaluation protocol

Both suites cover Online Boutique (OB), Sock Shop (SS) and Train Ticket (TT). Each system uses five folds of collection groups. One fold is held out for testing, the next for validation and the other three for training. The [split guide](splits/README.md) lists incident counts, group counts and fold sizes.

Only system-level rank counts are shared. The 12 incidents below illustrate preprocessing. They contain no model predictions and are not the input to the results check.

## Explore a real benchmark incident

Open the [RE2-OB bin counts](samples/RE2-OB/bins.tsv) and look for `1705340542`, `diagnosis`, bin `0`. In the first 15 seconds after fault injection, the tool retained 15 metric rows, 1,731 log records and 3,936 completed spans. Compare the [CPU readings](samples/RE2-OB/metrics.tsv) with the [first log and span in each bin](samples/RE2-OB/events.tsv).

The [sample guide](samples/README.md) covers two incidents from each of six RE2 and RE3 subsets. It explains the sampling rule, missing values and how to check the counts against the [original data](samples/DATA_SOURCES.md).

## Run the examples

The following two tools can be run independently. Both command-line demos below run on synthetic data without downloading [RCAEval](https://github.com/phamquiluan/RCAEval).

| Tool | Input | Output |
| --- | --- | --- |
| [Preprocess telemetry](#try-preprocessing) | Metrics, optional logs and traces, and an injection time | Time-aligned tables and counts per 15-second bin |
| [Evaluate rankings](#evaluate-existing-scores) | Service scores from your own method and a labeled root cause for each incident | AC@1, AC@3, AC@5, Avg@5 and MRR by system and overall |

If you already have scores, you can skip preprocessing and [evaluate them directly](#evaluate-existing-scores).

## Try preprocessing

Use Python 3.10+ in a fresh environment. Run these commands from the repository root.

```sh
python -m pip install -r requirements.txt
python examples/make_demo.py raw/demo
python preprocess.py raw/demo --subset RE3-OB --out output
```

Open `output/RE3-OB-1700000000/bins.csv` to see when each signal was observed. The synthetic example produces six metric rows, four log records and three spans. The first diagnosis bin contains two metric samples, two log records and one completed span. The span starts before the incident and ends 0.2 seconds after it. The second bin starts at exactly 15 seconds.

Each incident has a separate output directory named after its subset and injection time. To run again, choose fresh demo and output paths. Keep output outside the input tree.

| File | Contents |
| --- | --- |
| `metrics.parquet` | Original metric columns with missing values preserved |
| `logs.parquet` | Service, optional instance, normalized template and usability flag |
| `traces.parquet` | Service, trace and span identifiers, parent ID, duration and end time |
| `bins.csv` | Counts for each 15-second bin, including empty bins |
| `summary.json` | Injection time, subset, bin width and retained row counts |

The three Parquet tables share `window`, `bin`, `offset_us`, `source_row` and `timestamp_us`. Rows and bins are zero-based. Source rows refer to the original table before filtering. Timestamps use UTC microseconds. For spans, the timestamp marks the start and the offset and bin refer to completion.

The reference window is [−600, −30) seconds relative to injection and the diagnosis window is [0, 180). Each starts at bin 0. A reference span must also start inside the reference window. The two windows contain 38 and 12 bins respectively. A missing log or trace file produces no corresponding Parquet file, blank counts and a JSON `null`. An available file with no retained rows yields zero counts.

## Use local benchmark data

Obtain [RE2](https://huggingface.co/datasets/phamquiluan/RCAEval/tree/8b6c06a7a15bcecdbf70b611a13b789c5925dc17) or [RE3](https://zenodo.org/records/14590730) from the original providers under their terms. For RE2, group the downloaded incident directories by system. For example, place directories whose names start with `re2ob_` under `raw/RE2/RE2-OB/`. Place those starting with `re2ss_` and `re2tt_` under `raw/RE2/RE2-SS/` and `raw/RE2/RE2-TT/`, respectively. For RE3, extract the archive for the desired subset.

Pass one subset directory or a single incident directory at a time. The script finds `inject_time.txt` recursively and does not read root-cause labels. Supply the correct subset, one of RE2-OB, RE2-SS, RE2-TT, RE3-OB, RE3-SS and RE3-TT.

```sh
python preprocess.py raw/RE2/RE2-OB --subset RE2-OB --out output/re2
python preprocess.py raw/RE3/RE3-TT --subset RE3-TT --out output/re3
```

| Input per incident | RE2 | RE3 |
| --- | --- | --- |
| Injection time, seconds | `inject_time.txt` | `inject_time.txt` |
| Metrics, seconds | `metrics.parquet` | `simple_metrics.csv` |
| Optional logs | `logs.parquet`, seconds | `logs.csv`, nanoseconds |
| Optional spans, microseconds | `traces.parquet` | `traces.csv` |

For Online Boutique, `frontendservice` maps to `frontend` in logs and traces. Log templates preserve diagnostic codes in recognized formats such as `HTTP 503` and `status=503`. The script marks blank messages and messages matching predefined fault-control patterns as unusable. Counts include all retained rows. Templates can still contain sensitive text. Keep raw files and full preprocessing outputs private. The [public extracts](samples/README.md) omit log text, templates, instance names and trace identifiers.

## Evaluate existing scores

Run the evaluator from the repository root with Python 3.10 or later. It uses only the standard library.

```sh
python evaluate.py examples/synthetic.json
```

[The example](examples/synthetic.json) is a JSON array for one dataset. Each object contains a unique incident `id`, a `system` name, a labeled `root` service and a `scores` mapping from service names to finite numbers or `null`. Higher scores rank first. Include an unscored root with a null score to give the incident zero credit.

AC@k measures how often the root ranks among the first k services. Avg@5 averages AC@1 through AC@5. MRR is the mean reciprocal rank of the root. Ties receive their expected credit. Results are averaged within systems, then equally across systems.

For example, in `demo-2` the services `red` and `blue` tie for first place. The labeled root, `red`, is equally likely to rank first or second. It contributes 0.5 to AC@1 and 0.75 to MRR. In `demo-4`, the root has a null score, so the incident remains in the denominator and contributes zero to all five metrics.

| Synthetic example | AC@1 | AC@3 | AC@5 | Avg@5 | MRR |
| --- | ---: | ---: | ---: | ---: | ---: |
| Overall | 0.375 | 0.500 | 0.750 | 0.575 | 0.500 |

## Run the tests

Install the [preprocessing dependencies](requirements.txt) first. Run both checks from the repository root. The [workflow](.github/workflows/tests.yml) also runs them on pushes to `main` and pull requests targeting `main`.

```sh
python evaluation/verify_results.py
python -m unittest discover -s tests -v
```

## Release plan and scope

| Task | Available materials |
| --- | --- |
| Check the results | [Rank counts and verifier](evaluation/README.md) and [fold totals](splits/README.md) |
| Inspect the telemetry | [Data sources](samples/DATA_SOURCES.md), [preprocessing code](preprocess.py) and [12 processed examples](samples/README.md) |
| Evaluate your own scores | [Ranking tool](evaluate.py) and [synthetic input](examples/synthetic.json) |
| Test the tools | [Unit tests](tests/) and [workflow runs](https://github.com/Culaccin00/EviKAR/actions/workflows/tests.yml) |

We plan to release the full implementation, experiment configurations and reproduction instructions after acceptance, subject to applicable data and software licenses. The current materials support checks of aggregate metrics. They cannot regenerate the predictions from raw telemetry.

No open-source license is granted for the EviKAR code. The RCAEval extracts are covered by their [source terms and notices](samples/THIRD_PARTY_NOTICES.md).
