"""Check grouped fold totals and recompute metrics from aggregate rank counts."""

import csv
from fractions import Fraction
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SYSTEMS = ("OB", "SS", "TT")
# Incident count and collection group count for each benchmark subset.
DESIGN = {
    "RE2": {"OB": (90, 30), "SS": (90, 30), "TT": (90, 30)},
    "RE3": {"OB": (30, 10), "SS": (30, 9), "TT": (30, 8)},
}
METRICS = ("AC@1", "AC@3", "AC@5", "Avg@5", "MRR")
RANKS = tuple(f"rank_{i}" for i in range(1, 13))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def table(path, fields, keys):
    """Reject missing, repeated or unexpected rows and columns."""
    result = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, delimiter="\t", strict=True)
        require(next(rows, []) == list(fields), f"{path.name}: unexpected header")
        for line, values in enumerate(rows, 2):
            label = f"{path.name} line {line}"
            require(len(values) == len(fields), f"{label}: wrong column count")
            key = tuple(values[:len(keys[0])])
            require(key in keys, f"{label}: unknown key {key}")
            require(key not in result, f"{label}: duplicate {key}")
            result[key] = dict(zip(fields, values))
    require(set(result) == set(keys), f"{path.name}: missing rows")
    return result


def number(value):
    require(value.isascii() and value.isdecimal(), f"Invalid count: {value!r}")
    return int(value)


def check_folds(rows, n, groups, label):
    tests = [number(r["test"]) for r in rows]
    sizes = [number(r["test_groups"]) for r in rows]
    require(sum(tests) == n, f"{label}: test count mismatch")
    require(sum(sizes) == groups, f"{label}: group count mismatch")
    for i, row in enumerate(rows):
        train = number(row["train"])
        validation = number(row["validation"])
        where = f"{label} fold {i + 1}"
        require(0 < sizes[i] <= tests[i], f"{where}: invalid group count")
        require(validation == tests[(i + 1) % 5], f"{where}: validation size")
        require(train > 0 and train + validation + tests[i] == n,
                f"{where}: partition sizes")


def metrics(counts):
    """All labeled roots in these tables have a single, finite rank."""
    n = sum(counts)
    hits = [Fraction(sum(counts[:k]), n) for k in range(1, 6)]
    mrr = sum(Fraction(count, i) for i, count in enumerate(counts, 1)) / n
    return hits[0], hits[2], hits[4], sum(hits) / 5, mrr


def verify():
    pairs = [(ds, system) for ds in DESIGN for system in SYSTEMS]
    keys = [(*pair, str(i)) for pair in pairs for i in range(1, 6)]
    folds = table(HERE.parent / "splits" / "fold_counts.tsv",
                  "dataset system test_fold train validation test test_groups".split(),
                  keys)
    ranks = table(HERE / "rank_counts.tsv",
                  ("dataset", "system", "incidents", *RANKS), pairs)
    reported = table(HERE / "overall_metrics.tsv",
                     ("dataset", "incidents", "top1_hits", *METRICS),
                     [(ds,) for ds in DESIGN])
    print("Dataset   System   Top-1       " + "   ".join(METRICS))
    for ds, systems in DESIGN.items():
        per_system = []
        total = hits = 0
        for system in SYSTEMS:
            key = (ds, system)
            label = f"{ds}-{system}"
            n, groups = systems[system]
            check_folds([folds[(*key, str(i))] for i in range(1, 6)],
                        n, groups, label)
            row = ranks[key]
            counts = [number(row[k]) for k in RANKS]
            require(sum(counts) == number(row["incidents"]) == n,
                    f"{label}: rank count mismatch")
            total += n
            hits += counts[0]
            values = metrics(counts)
            per_system.append(values)
            show(ds, system, counts[0], n, values)
        overall = [sum(col) / len(per_system) for col in zip(*per_system)]
        expected = reported[(ds,)]
        require(number(expected["incidents"]) == total, f"{ds}: incident total")
        require(number(expected["top1_hits"]) == hits, f"{ds}: top-1 total")
        for name, value in zip(METRICS, overall):
            got = f"{float(value):.3f}"
            require(got == expected[name], f"{ds} {name}: computed {got}, "
                    f"expected {expected[name]}")
        show(ds, "all", hits, total, overall)
    print("PASS: fold totals agree and all ten overall metrics match at 3 decimals.")


def show(ds, system, hits, total, values):
    ratio = f"{hits}/{total}"
    scores = "   ".join(f"{float(v):.3f}" for v in values)
    print(f"{ds:<10}{system:<9}{ratio:<12}{scores}")


if __name__ == "__main__":
    try:
        verify()
    except (OSError, ValueError, csv.Error) as error:
        sys.exit(f"FAIL: {error}")
