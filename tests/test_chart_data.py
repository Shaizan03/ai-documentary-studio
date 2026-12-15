
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1]
        / ".agents/skills/ai-documentary-studio/scripts")
)

from validate_project import validate_chart_data


class ChartDataTests(unittest.TestCase):

    def check(self, labels, values, unit=""):
        validate_chart_data({
            "labelsJson": json.dumps(labels),
            "valuesJson": json.dumps(values),
            "unit": unit
        })

    def test_valid_data(self):
        self.check(["A", "B", "C"], [10, 20, 30], "%")

    def test_zero_values(self):
        self.check(["A", "B"], [0, 0])

    def test_decimal_values(self):
        self.check(["A"], [1.25])

    def test_legacy_project(self):
        validate_chart_data({"title": "Legacy chart"})

    def test_invalid_json(self):
        with self.assertRaises(ValueError):
            validate_chart_data({
                "labelsJson": "[broken",
                "valuesJson": "[1]"
            })

    def test_missing_values(self):
        with self.assertRaises(ValueError):
            validate_chart_data({"labelsJson": '["A"]'})

    def test_mismatched_lengths(self):
        with self.assertRaises(ValueError):
            self.check(["A", "B"], [1])

    def test_empty_data(self):
        with self.assertRaises(ValueError):
            self.check([], [])

    def test_too_many_categories(self):
        with self.assertRaises(ValueError):
            self.check(["A"] * 6, [1] * 6)

    def test_negative_value(self):
        with self.assertRaises(ValueError):
            self.check(["A"], [-1])

    def test_nonfinite_value(self):
        with self.assertRaises(ValueError):
            self.check(["A"], [float("inf")])

    def test_boolean_value(self):
        with self.assertRaises(ValueError):
            self.check(["A"], [True])

    def test_numeric_string(self):
        with self.assertRaises(ValueError):
            self.check(["A"], ["12"])

    def test_blank_label(self):
        with self.assertRaises(ValueError):
            self.check([" "], [1])

    def test_long_label(self):
        with self.assertRaises(ValueError):
            self.check(["A" * 31], [1])

    def test_long_unit(self):
        with self.assertRaises(ValueError):
            self.check(["A"], [1], "X" * 13)


if __name__ == "__main__":
    unittest.main()
