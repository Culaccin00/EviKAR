"""Prepare one incident or an extracted RCAEval subset without reading labels."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from preprocessing.tables import LIMITS, US, WIDTH, epoch_us, logs, metrics, traces

SUBSETS = [d + "-" + s for d in ("RE2", "RE3") for s in ("OB", "SS", "TT")]


def write_case(directory, target, subset):
    dataset, system = subset.split("-")
    anchor = int(
        (directory / "inject_time.txt").read_text(encoding="utf-8-sig").strip()
    )
    anchor = int(epoch_us(pd.Series([anchor]), "s").iloc[0])
    ext = ".parquet" if dataset == "RE2" else ".csv"
    metric_path = directory / (
        "metrics.parquet" if dataset == "RE2" else "simple_metrics.csv"
    )
    report = {
        "subset": subset,
        "anchor_us": anchor,
        "bin_seconds": WIDTH // US,
        "rows": {},
    }
    counts = pd.DataFrame(
        [
            (name, i, (lo + i * WIDTH) // US)
            for name, (lo, hi) in LIMITS.items()
            for i in range((hi - lo) // WIDTH)
        ],
        columns=["window", "bin", "start_s"],
    )
    counts = counts.set_index(["window", "bin"])
    for name, func, args in [
        ("metrics", metrics, (metric_path, anchor)),
        ("logs", logs, (directory / ("logs" + ext), anchor, dataset, system)),
        ("traces", traces, (directory / ("traces" + ext), anchor, system)),
    ]:
        frame = func(*args)
        if frame is None:
            report["rows"][name] = None
            counts[name] = pd.NA
            continue
        report["rows"][name] = len(frame)
        counts[name] = (
            frame.groupby(["window", "bin"]).size().reindex(counts.index, fill_value=0)
        )
        frame.to_parquet(target / (name + ".parquet"), index=False, engine="pyarrow")
        del frame
    counts.to_csv(target / "bins.csv", encoding="utf-8")
    (target / "summary.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    return report


def prepare(source, output, subset):
    if subset not in SUBSETS:
        raise ValueError("Unknown subset")
    source, output = Path(source).resolve(), Path(output).resolve()
    if source == output or source in output.parents:
        raise ValueError("Keep the output directory outside the input directory")
    inputs = sorted(p.parent for p in source.rglob("inject_time.txt") if p.is_file())
    if not inputs:
        raise ValueError(
            "No incident found. Point to a single incident or an extracted subset."
        )
    output.mkdir(parents=True, exist_ok=True)
    targets = []
    for directory in inputs:
        if any(part in SUBSETS and part != subset for part in directory.parts):
            raise ValueError(
                "Folder name conflicts with --subset. Supply one subset at a time."
            )
        t = int((directory / "inject_time.txt").read_text(encoding="utf-8-sig").strip())
        targets.append(output / f"{subset}-{t}")
    if len(set(targets)) != len(inputs):
        raise ValueError("Duplicate injection times. Supply a single subset.")
    if any(target.exists() for target in targets):
        raise FileExistsError(
            "An output case already exists. Use a fresh output directory."
        )
    for directory, target in zip(inputs, targets):
        with TemporaryDirectory(dir=output) as temp:
            pending = Path(temp) / "case"
            pending.mkdir()
            summary = write_case(directory, pending, subset)
            pending.rename(target)
        yield target, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument(
        "--subset",
        required=True,
        choices=SUBSETS,
    )
    parser.add_argument("--out", type=Path, default=Path("output"))
    args = parser.parse_args()
    try:
        for path, report in prepare(args.source, args.out, args.subset):
            print(path.name, report["rows"], flush=True)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
