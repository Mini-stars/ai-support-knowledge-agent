import unittest
from evaluation.metrics import compute_metrics


class MetricsTests(unittest.TestCase):
    def test_scores(self):
        records = [
            {"expected": "SUPPORTED", "actual": "SUPPORTED"},
            {"expected": "SUPPORTED", "actual": "UNSUPPORTED"},
            {"expected": "UNSUPPORTED", "actual": "UNSUPPORTED"},
            {"expected": "UNCERTAIN", "actual": "UNCERTAIN"},
            {"expected": "SUPPORTED", "actual": None},
        ]
        matrix, scores, valid, invalid = compute_metrics(records)
        self.assertEqual((valid, invalid), (4, 1))
        self.assertEqual(matrix["SUPPORTED"]["UNSUPPORTED"], 1)
        self.assertAlmostEqual(scores["SUPPORTED"]["recall"], 0.5)
        self.assertAlmostEqual(scores["UNSUPPORTED"]["precision"], 0.5)
        self.assertAlmostEqual(scores["UNCERTAIN"]["f1"], 1.0)


if __name__ == "__main__":
    unittest.main()
