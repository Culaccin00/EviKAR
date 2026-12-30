"""Evaluate precomputed service rankings for one dataset using the standard library."""

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import fmean

METRICS = ("AC@1", "AC@3", "AC@5", "Avg@5", "MRR")


def _name(value):
    return isinstance(value, str) and bool(value.strip())


def metric(scores, root):
    """Expected metrics for a labeled service under uniform tie breaking."""
    if not isinstance(scores, dict) or not all(map(_name, scores)):
        raise ValueError("scores must map service names to numbers or null")
    if not _name(root) or root not in scores:
        raise ValueError("include the root in scores, using null if unscored")
    values = [s for s in scores.values() if s is not None]
    for s in values:
        if type(s) is int or (type(s) is float and math.isfinite(s)):
            continue
        raise ValueError("scores must be finite numbers or null")

    target = scores[root]
    if target is None:
        return dict.fromkeys(METRICS, 0.0)
    higher = sum(s > target for s in values)
    tied = values.count(target)
    # The true service occupies one of ranks higher+1 through higher+tied.
    hits = [min(max(k - higher, 0), tied) / tied for k in range(1, 6)]
    rr = fmean(1 / rank for rank in range(higher + 1, higher + tied + 1))
    return dict(zip(METRICS, (hits[0], hits[2], hits[4], fmean(hits), rr)))


def _mean(rows):
    return {key: fmean(row[key] for row in rows) for key in METRICS}


def evaluate(cases):
    """Average within each system, then give each system equal weight."""
    if not isinstance(cases, list) or not cases:
        raise ValueError("expected a nonempty JSON array of incidents")
    grouped = defaultdict(list)
    seen = set()
    for i, case in enumerate(cases, 1):
        if not isinstance(case, dict) or set(case) != {"id", "system", "root", "scores"}:
            raise ValueError(f"incident {i} requires exactly id, system, root, scores")
        key, system = case["id"], case["system"]
        if not _name(key) or not _name(system):
            raise ValueError(f"incident {i} needs nonempty id and system strings")
        if key in seen:
            raise ValueError(f"duplicate incident id {key!r}")
        seen.add(key)
        try:
            grouped[system].append(metric(case["scores"], case["root"]))
        except ValueError as exc:
            raise ValueError(f"incident {key!r}: {exc}") from exc

    means = {name: _mean(grouped[name]) for name in sorted(grouped)}
    return {"incidents": len(cases), "by_system": means, "overall": _mean(means.values())}


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def load_cases(path):
    with Path(path).open(encoding="utf-8-sig") as stream:
        return json.load(stream, object_pairs_hook=_unique_object)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="JSON array of scored incidents")
    args = parser.parse_args()
    try:
        result = evaluate(load_cases(args.input))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
