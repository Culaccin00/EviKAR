import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from examples.make_demo import make_case
from preprocess import prepare
from preprocessing.tables import epoch_us


class PreprocessTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name) / "raw"
        self.output = Path(temp.name) / "out"
        make_case(self.source)

    def run_case(self, subset="RE3-OB"):
        ((output, report),) = list(prepare(self.source, self.output, subset))
        return output, report

    def test_inclusive_start_exclusive_end(self):
        folder, rep = self.run_case()
        self.assertEqual(rep["rows"], {"metrics": 6, "logs": 4, "traces": 3})
        self.assertEqual(json.loads((folder / "summary.json").read_text()), rep)
        frame = pd.read_parquet(folder / "metrics.parquet")
        self.assertEqual(list(frame.source_row), [1, 2, 5, 6, 7, 8])
        self.assertEqual(list(frame.bin), [0, 37, 0, 0, 1, 11])
        self.assertEqual(list(frame.window), ["reference"] * 2 + ["diagnosis"] * 4)
        counts = pd.read_csv(folder / "bins.csv")
        self.assertEqual(len(counts), 50)
        self.assertEqual(
            counts[["metrics", "logs", "traces"]].sum().to_dict(), rep["rows"]
        )

    def test_log_template_and_name(self):
        folder, _ = self.run_case()
        logs = pd.read_parquet(folder / "logs.parquet")
        self.assertNotIn("message", logs)
        self.assertEqual(list(logs.source_row), [1, 2, 4, 0])
        self.assertEqual(logs.service[1], "frontend")
        self.assertEqual(logs.offset_us[1], 123)
        self.assertIn("<ip>", logs.template[1])
        self.assertIn("http 503", logs.template[3])
        self.assertFalse(logs.usable[2])

    def test_completion_and_leading_zeroes(self):
        folder, _ = self.run_case()
        spans = pd.read_parquet(folder / "traces.parquet")
        self.assertEqual(list(spans.bin), [36, 0, 1])
        self.assertEqual(list(spans.trace_id), ["001", "002", "003"])
        self.assertEqual(spans.parent_span_id[1], "001")
        self.assertEqual(spans.offset_us[1], 200000)

    def test_missing_versus_empty(self):
        (self.source / "logs.csv").unlink()
        p = self.source / "traces.csv"
        pd.read_csv(p, nrows=0).to_csv(p, index=False)
        folder, rep = self.run_case("RE3-SS")
        self.assertIsNone(rep["rows"]["logs"])
        self.assertFalse((folder / "logs.parquet").exists())
        self.assertEqual(rep["rows"]["traces"], 0)
        counts = pd.read_csv(folder / "bins.csv")
        self.assertTrue(counts.logs.isna().all())
        self.assertTrue(counts.traces.eq(0).all())

    def test_parquet_and_batch(self):
        src = self.source.parent / "RE2-TT"
        for i in range(2):
            make_case(src / str(i), "RE2", 1700000000 + 1000 * i)
        outputs = list(prepare(src, self.output, "RE2-TT"))
        self.assertEqual(len(outputs), 2)
        for folder, _ in outputs:
            logs = pd.read_parquet(folder / "logs.parquet")
            self.assertEqual(logs.offset_us[1], 0)
            self.assertEqual(logs.service[1], "frontendservice")

    def test_bad_units(self):
        with self.assertRaises(ValueError):
            epoch_us(pd.Series([1700000000]), "ns")

    def test_negative_span_rejected(self):
        path = self.source / "traces.csv"
        spans = pd.read_csv(path)
        spans.loc[0, "duration"] = -1
        spans.to_csv(path, index=False)
        with self.assertRaises(ValueError):
            self.run_case()
        self.assertFalse(list(self.output.iterdir()))

    def test_preserve_prior_output(self):
        folder, _ = self.run_case()
        with self.assertRaises(FileExistsError):
            self.run_case()
        self.assertTrue((folder / "summary.json").exists())

    def test_reject_mixed_subsets(self):
        make_case(self.source / "RE3-SS", anchor=1700000001)
        with self.assertRaises(ValueError):
            self.run_case()
