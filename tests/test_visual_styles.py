
import sys
import json
import unittest
from pathlib import Path

skill = (
    Path(__file__).resolve().parents[1]
    / ".agents/skills/ai-documentary-studio"
)

sys.path.insert(0, str(skill / "scripts"))

from build_subtitles_html import (
    build_style_css,
    build_transition_js
)


class VisualStyleTests(unittest.TestCase):

    def setUp(self):
        self.styles = json.loads(
            (skill / "config/styles.json")
            .read_text(encoding="utf-8")
        )
        self.scenes = [
            {"id": "scene1", "start": 0, "duration": 5},
            {"id": "scene2", "start": 5, "duration": 5}
        ]

    def test_five_distinct_designs(self):
        designs = {
            build_style_css(name)
            for name in self.styles
        }
        self.assertEqual(len(designs), 5)

    def test_distinct_landscape_motion(self):
        motions = {
            build_transition_js(self.scenes, cfg)
            for cfg in self.styles.values()
        }
        self.assertEqual(len(motions), 5)

    def test_distinct_vertical_motion(self):
        motions = {
            build_transition_js(self.scenes, cfg, True)
            for cfg in self.styles.values()
        }
        self.assertEqual(len(motions), 5)

    def test_vertical_cinematic_no_zoom(self):
        js = build_transition_js(
            self.scenes, self.styles["cinematic"], True
        )
        self.assertNotIn("scale:1.01", js)

    def test_short_scene_transition(self):
        js = build_transition_js(
            [{"id":"short", "start":0, "duration":0.5}],
            self.styles["historical"]
        )
        self.assertIn("duration:0.1000", js)

    def test_scene_timing_preserved(self):
        js = build_transition_js(
            self.scenes, self.styles["cinematic"]
        )
        self.assertIn(",5.0);", js)
        self.assertEqual(len(js.splitlines()), 2)

    def test_unknown_style_rejected(self):
        with self.assertRaises(ValueError):
            build_style_css("unknown")


if __name__ == "__main__":
    unittest.main()
