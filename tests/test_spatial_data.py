
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1]
        / ".agents/skills/ai-documentary-studio/scripts")
)

from validate_project import (
    validate_map_data,
    validate_timeline_data
)


class SpatialDataTests(unittest.TestCase):

    def point(self, lat=10, lon=20, label="Location"):
        return {"lat": lat, "lon": lon, "label": label}

    def check_map(self, points):
        validate_map_data({
            "pointsJson": json.dumps(points)
        })

    def check_timeline(self, events):
        validate_timeline_data({
            "eventsJson": json.dumps(events)
        })

    def test_valid_map(self):
        self.check_map([
            self.point(),
            self.point(30, 40, "Destination")
        ])

    def test_single_point(self):
        self.check_map([self.point()])

    def test_coordinate_boundaries(self):
        self.check_map([
            self.point(-90, -180),
            self.point(90, 180)
        ])

    def test_invalid_latitude(self):
        with self.assertRaises(ValueError):
            self.check_map([self.point(91)])

    def test_invalid_longitude(self):
        with self.assertRaises(ValueError):
            self.check_map([self.point(10, 181)])

    def test_nonfinite_coordinate(self):
        with self.assertRaises(ValueError):
            self.check_map([self.point(float("nan"))])

    def test_boolean_coordinate(self):
        with self.assertRaises(ValueError):
            self.check_map([self.point(True)])

    def test_duplicate_coordinates(self):
        with self.assertRaises(ValueError):
            self.check_map([self.point(), self.point()])

    def test_empty_map(self):
        with self.assertRaises(ValueError):
            self.check_map([])

    def test_long_map_label(self):
        with self.assertRaises(ValueError):
            self.check_map([self.point(label="X" * 31)])

    def test_valid_timeline(self):
        self.check_timeline([
            {"date": "1973", "label": "First event"},
            {"date": "1979", "label": "Second event"}
        ])

    def test_empty_timeline(self):
        with self.assertRaises(ValueError):
            self.check_timeline([])

    def test_missing_date(self):
        with self.assertRaises(ValueError):
            self.check_timeline([{"label": "Event"}])

    def test_blank_event(self):
        with self.assertRaises(ValueError):
            self.check_timeline([
                {"date": "1973", "label": " "}
            ])

    def test_too_many_events(self):
        with self.assertRaises(ValueError):
            self.check_timeline([
                {"date": "1973", "label": "Event"}
            ] * 5)

    def test_invalid_json(self):
        with self.assertRaises(ValueError):
            validate_map_data({"pointsJson": "[broken"})

    def test_invalid_record(self):
        with self.assertRaises(ValueError):
            self.check_timeline(["invalid"])

    def test_legacy_compatibility(self):
        validate_map_data({"title": "Old map"})
        validate_timeline_data({"title": "Old timeline"})


if __name__ == "__main__":
    unittest.main()
