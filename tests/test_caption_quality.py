
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(
    Path(__file__).resolve().parents[1] /
    ".agents/skills/ai-documentary-studio/scripts"
))

from generate_tts import group_events_to_cues

class CaptionQualityTests(unittest.TestCase):

    def check_cues(self, text, events, duration):
        cues = group_events_to_cues(
            events, text, duration, 8, 46
        )
        self.assertEqual(
            " ".join(c["text"] for c in cues),
            " ".join(text.split())
        )
        for cue in cues:
            self.assertLessEqual(len(cue["text"].split()), 8)
            self.assertLessEqual(
                len(cue["text"].encode("utf-16-le")) // 2, 46
            )
            self.assertGreater(cue["end"], cue["start"])
            self.assertLessEqual(cue["end"] - cue["start"], 3.501)
            self.assertGreaterEqual(cue["start"], 0)
            self.assertLessEqual(cue["end"], duration + 0.001)

        for a, b in zip(cues, cues[1:]):
            self.assertLessEqual(a["end"], b["start"])

    def test_english(self):
        self.check_cues("Space technology changed history.", [], 4)

    def test_hindi(self):
        self.check_cues("\u0906\u091c \u0939\u092e \u0905\u0902\u0924\u0930\u093f\u0915\u094d\u0937 \u0915\u0940 \u0915\u0939\u093e\u0928\u0940 \u091c\u093e\u0928\u0947\u0902\u0917\u0947\u0964", [], 4)

    def test_hinglish(self):
        self.check_cues("\u0906\u091c \u0939\u092e space technology \u0915\u0940 amazing journey \u0926\u0947\u0916\u0947\u0902\u0917\u0947\u0964", [], 4)

    def test_long_narration(self):
        self.check_cues(" ".join(["documentary"] * 30), [], 15)

    def test_incomplete_boundaries(self):
        events = [{"type": "WordBoundary", "text": "space",
                   "start": 0.1, "end": 0.5}]
        self.check_cues("Today we explore space.", events, 3)

    def test_oversized_word(self):
        with self.assertRaises(ValueError):
            group_events_to_cues([], "x" * 47, 2, 8, 46)

    def test_measured_boundaries(self):
        events = [
            {"type": "WordBoundary", "text": "Hello",
             "start": 0.1, "end": 0.5},
            {"type": "WordBoundary", "text": "world",
             "start": 0.5, "end": 1.2}
        ]
        self.check_cues("Hello world!", events, 2)

    def test_empty_narration(self):
        self.assertEqual(
            group_events_to_cues([], "", 1, 8, 46), []
        )
