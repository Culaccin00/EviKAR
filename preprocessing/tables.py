"""Convert raw RCAEval telemetry into time-aligned, label-free tables."""

from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from .templates import CONTROL, normalize_request, parse_message

US = 1_000_000
WIDTH = 15 * US
LIMITS = {"reference": (-600 * US, -30 * US), "diagnosis": (0, 180 * US)}


def integers(series):
    x = pd.to_numeric(series, errors="raise")
    if x.isna().any() or not np.isfinite(x).all() or (x % 1 != 0).any():
        raise ValueError("Expected finite integer times and durations")
    if (x < 0).any() or (x > np.iinfo(np.int64).max).any():
        raise ValueError("Time or duration out of range")
    return x.astype("int64")


def epoch_us(series, unit):
    x = integers(series)
    scale = {"s": 1, "ms": 1000, "us": US, "ns": 1000 * US}[unit]
    if (x < 946684800 * scale).any() or (x >= 4102444800 * scale).any():
        raise ValueError(
            "Expected UTC dates in 2000–2099. Check the dataset and units."
        )
    return x // 1000 if unit == "ns" else x * (US // scale)


def read_table(path: Path, required, optional=()):
    if not path.exists():
        return None
    parquet = path.suffix == ".parquet"
    names = (
        pq.ParquetFile(path).schema_arrow.names
        if parquet
        else pd.read_csv(path, nrows=0).columns
    )
    if missing := set(required) - set(names):
        raise ValueError(f"{path.name} lacks {sorted(missing)}")
    cols = list(required) + [k for k in optional if k in names]
    if parquet:
        return pd.read_parquet(path, columns=cols, engine="pyarrow")
    ids = {name: "string" for name in cols if name.endswith("ID")}
    return pd.read_csv(path, usecols=cols, dtype=ids, low_memory=False)


def services(series, system):
    values = series.astype("string").fillna("").str.strip()
    if values.eq("").any():
        raise ValueError("Empty service name")
    return values.replace({"frontendservice": "frontend"}) if system == "OB" else values


def align(frame, anchor, time_column):
    """Assign bin zero at the beginning of each half-open window."""
    dt = frame[time_column] - anchor
    lo, stop = LIMITS["reference"]
    reference = (dt >= lo) & (dt < stop)
    if time_column == "end_us":
        reference &= frame["timestamp_us"] >= anchor + lo
    diagnosis = (dt >= 0) & (dt < LIMITS["diagnosis"][1])
    selected = frame.loc[reference | diagnosis].copy()
    relative = dt.loc[selected.index]
    selected["window"] = np.where(relative < 0, "reference", "diagnosis")
    selected["offset_us"] = relative
    selected["bin"] = np.where(relative < 0, relative - lo, relative) // WIDTH
    selected["source_row"] = selected.index
    return selected.sort_values([time_column, "source_row"], ignore_index=True)


def metrics(path, anchor):
    table = (
        pd.read_parquet(path)
        if path.suffix == ".parquet"
        else pd.read_csv(path, low_memory=False)
    )
    if "time" not in table or len(table.columns) < 2:
        raise ValueError("Expected time and at least one metric")
    timestamps = epoch_us(table.pop("time"), "s")
    if set(table) & {"offset_us", "bin", "window", "timestamp_us", "source_row"}:
        raise ValueError("Metric name conflicts with alignment metadata")
    table = table.astype("float64").copy()
    if np.isinf(table.to_numpy()).any():
        raise ValueError("Infinite metric value")
    table.insert(0, "timestamp_us", timestamps)
    return align(table, anchor, "timestamp_us")


def logs(path, anchor, dataset, system):
    raw = read_table(path, ["timestamp", "container_name", "message"], ["pod_name"])
    if raw is None:
        return None
    raw["timestamp_us"] = epoch_us(
        raw.pop("timestamp"), "s" if dataset == "RE2" else "ns"
    )
    frame = align(raw, anchor, "timestamp_us")
    frame["service"] = services(frame.pop("container_name"), system)
    if "pod_name" in frame:
        frame.rename(columns={"pod_name": "instance"}, inplace=True)
    text = frame.pop("message").astype("string").fillna("")
    parser = normalize_request if system == "OB" else parse_message
    frame["template"] = text.map({s: parser(s) for s in text.unique()}).astype("string")
    frame["usable"] = text.str.strip().ne("") & ~text.str.contains(
        CONTROL.pattern, case=False
    )
    return frame


def traces(path, anchor, system):
    columns = [
        "startTime",
        "serviceName",
        "traceID",
        "spanID",
        "parentSpanID",
        "duration",
    ]
    raw = read_table(path, columns, ["operationName", "startTimeMillis"])
    if raw is None:
        return None
    raw["timestamp_us"] = epoch_us(raw.pop("startTime"), "us")
    if "startTimeMillis" in raw:
        coarse = epoch_us(raw.pop("startTimeMillis"), "ms")
        if ((raw.timestamp_us - coarse).abs() >= 1000).any():
            raise ValueError("Span start timestamps disagree by at least 1 ms")
    raw["duration_us"] = integers(raw.pop("duration"))
    raw["end_us"] = raw.timestamp_us + raw.duration_us
    if (raw.end_us < raw.timestamp_us).any():
        raise ValueError("Span end time overflow")
    frame = align(raw, anchor, "end_us")
    frame["service"] = services(frame.pop("serviceName"), system)
    frame.rename(
        columns={
            "traceID": "trace_id",
            "spanID": "span_id",
            "parentSpanID": "parent_span_id",
            "operationName": "operation",
        },
        inplace=True,
    )
    for col in ("trace_id", "span_id", "parent_span_id"):
        frame[col] = frame[col].astype("string").fillna("")
    return frame
