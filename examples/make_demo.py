"""Build tiny artificial RE2 or RE3 inputs. No network access required."""

import argparse
from pathlib import Path

import pandas as pd


def make_case(path, dataset="RE3", anchor=1700000000):
    path = Path(path)
    path.mkdir(parents=True, exist_ok=False)
    (path / "inject_time.txt").write_text(str(anchor), encoding="utf8")
    parquet = dataset == "RE2"

    def save(name, table):
        if parquet:
            table.to_parquet(path / (name + ".parquet"), index=False)
        else:
            table.to_csv(path / (name + ".csv"), index=False)

    times = [-601, -600, -31, -30, -1, 0, 14, 15, 179, 180]
    save(
        "metrics" if parquet else "simple_metrics",
        pd.DataFrame(
            {
                "time": [anchor + x for x in times],
                "frontend_cpu": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
                "blue_cpu": [1, 2, 3, 4, 5, 4, 3, 2, 1, 0],
            }
        ),
    )
    save(
        "logs",
        pd.DataFrame(
            {
                "timestamp": [
                    (anchor + x) * (1 if parquet else 10**9)
                    + (0 if parquet else 123456)
                    for x in [15, -60, 0, -2, 1]
                ],
                "container_name": ["blue", "blue", "frontendservice", "blue", "blue"],
                "message": [
                    "HTTP 503 request 18",
                    "HTTP 200 request 12",
                    "client 192.0.2.3",
                    "ignored",
                    "fault injection",
                ],
            }
        ),
    )
    save(
        "traces",
        pd.DataFrame(
            {
                "startTime": [(anchor + x) * 10**6 for x in [-61, -1, 14, 179]],
                "duration": [1000000, 1200000, 1000000, 1000000],
                "serviceName": ["blue", "frontendservice", "blue", "blue"],
                "operationName": ["lookup", "fetch", "lookup", "lookup"],
                "traceID": ["001", "002", "003", "004"],
                "spanID": ["010", "020", "030", "040"],
                "parentSpanID": ["", "001", "", ""],
            }
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--dataset", choices=["RE2", "RE3"], default="RE3")
    opts = parser.parse_args()
    make_case(opts.path, opts.dataset)
