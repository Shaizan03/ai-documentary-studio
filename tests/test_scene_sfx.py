
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(
    Path(__file__).resolve().parents[1] /
    ".agents/skills/ai-documentary-studio/scripts"
))

from produce_documentary import build_sfx_schedule

class SceneSfxTests(unittest.TestCase):

    def setUp(self):
        self.style = {
            "transitionSfx": "transition_whoosh.mp3",
            "animationSfx": "chart_tick.mp3"
        }

        self.scenes = [
            {
                "composition": "compositions/scene-" + name + ".html",
                "start": i * 4,
                "duration": 4
            }
            for i, name in enumerate(
                ["title", "chart", "map", "timeline", "media"]
            )
        ]

    def test_opening_reveal(self):
        cues = build_sfx_schedule(self.scenes, self.style)
        self.assertTrue(cues[0]["path"].endswith("reveal_hit.mp3"))

    def test_chart_tick(self):
        cues = build_sfx_schedule(self.scenes, self.style)
        self.assertTrue(cues[1]["path"].endswith("chart_tick.mp3"))

    def test_map_transition(self):
        cues = build_sfx_schedule(self.scenes, self.style)
        self.assertTrue(cues[2]["path"].endswith("transition_whoosh.mp3"))

    def test_style_specific_timeline(self):
        self.style["animationSfx"] = "reveal_hit.mp3"
        cues = build_sfx_schedule(self.scenes, self.style)
        self.assertTrue(cues[3]["path"].endswith("reveal_hit.mp3"))

    def test_schedule_bounds(self):
        cues = build_sfx_schedule(self.scenes, self.style)
        for cue, scene in zip(cues, self.scenes):
            self.assertGreaterEqual(cue["start"], scene["start"])
            self.assertLess(
                cue["start"], scene["start"] + scene["duration"]
            )
            self.assertGreater(cue["volume"], 0)
            self.assertLessEqual(cue["volume"], 0.25)

    def test_updated_scene_timing(self):
        self.scenes[1]["start"] = 7
        cues = build_sfx_schedule(self.scenes, self.style)
        self.assertAlmostEqual(cues[1]["start"], 7.35)

    def test_reject_unknown_effect(self):
        self.style["transitionSfx"] = "../../unknown.mp3"
        with self.assertRaises(ValueError):
            build_sfx_schedule(self.scenes, self.style)
