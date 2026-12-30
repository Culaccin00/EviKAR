import tempfile
import unittest
from pathlib import Path

from evaluate import METRICS, evaluate, load_cases, metric

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "synthetic.json"


class RankingTests(unittest.TestCase):
    def test_first(self):
        self.assertEqual(metric({"a": -3, "b": -4, "c": None}, "a"),
                         dict.fromkeys(METRICS, 1.0))

    def test_tied_first(self):
        row = metric({"a": 0, "b": 0}, "b")
        self.assertEqual(row["MRR"], 0.75)
        self.assertEqual(row["AC@1"], 0.5)
        self.assertEqual(row["Avg@5"], 0.9)

    def test_tie_across_cutoffs(self):
        row = metric({"a": 9, "b": 8, "c": 2, "d": 2, "e": 2, "f": 2}, "c")
        self.assertEqual(row["AC@3"], 0.25)
        self.assertEqual(row["AC@5"], 0.75)
        self.assertAlmostEqual(row["MRR"], (1/3 + 1/4 + 1/5 + 1/6) / 4)

    def test_beyond_fifth(self):
        row = metric({str(i): i for i in range(6)}, "0")
        self.assertEqual(row["Avg@5"], 0)
        self.assertAlmostEqual(row["MRR"], 1/6)

    def test_unscored(self):
        self.assertEqual(metric({"a": None, "b": 1}, "a"), dict.fromkeys(METRICS, 0))

    def test_invalid_scores(self):
        for bad in [float("nan"), float("inf"), True, "2", [], {}]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                metric({"a": None, "b": bad}, "a")

    def test_unknown_root(self):
        with self.assertRaises(ValueError):
            metric({"a": 0}, "b")

    def test_systems_have_equal_weight(self):
        cases = load_cases(EXAMPLE)
        self.assertEqual(evaluate(cases[:3])["overall"]["AC@1"], 0.375)

    def test_example(self):
        result = evaluate(load_cases(EXAMPLE))
        self.assertEqual(result["incidents"], 4)
        self.assertEqual(result["overall"], dict(zip(METRICS, (0.375, 0.5, 0.75, 0.575, 0.5))))

    def test_invalid_cases(self):
        case = load_cases(EXAMPLE)[0]
        for bad in ([], [case, case], [42], [{}], [dict(case, system=" ")]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                evaluate(bad)

    def test_duplicate_service(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "scores.json"
            path.write_text('[{"scores":{"a":1,"a":2}}]', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_cases(path)
