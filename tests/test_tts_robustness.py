
import json
import sys
import unittest
from pathlib import Path

SKILL = (
    Path(__file__).resolve().parents[1] /
    ".agents/skills/ai-documentary-studio"
)

sys.path.insert(0, str(SKILL / "scripts"))

from generate_tts import (
    resolve_voice_settings,
    validate_tts_request
)

class TtsRobustnessTests(unittest.TestCase):

    def setUp(self):
        self.config = json.loads(
            (SKILL / "config/studio.config.json")
            .read_text(encoding="utf-8")
        )

    def test_language_defaults(self):
        for language in ("en", "hi", "hinglish"):
            voice, rate, pitch = resolve_voice_settings(
                {"language": language}, self.config
            )

            settings = self.config["voices"][language]

            self.assertEqual(voice, settings["male_documentary"])
            self.assertEqual(rate, settings["defaultRate"])
            self.assertEqual(pitch, settings["defaultPitch"])

    def test_explicit_voice_preserved(self):
        result = resolve_voice_settings({
            "language": "hi",
            "voice": "hi-IN-SwaraNeural",
            "rate": "+5%",
            "pitch": "-2Hz"
        }, self.config)

        self.assertEqual(
            result, ("hi-IN-SwaraNeural", "+5%", "-2Hz")
        )

    def test_valid_multilingual_text(self):
        for text in [
            "Space technology",
            "\u0906\u091c",
            "\u0906\u091c space technology"
        ]:
            validate_tts_request(
                text, "en-US-AndrewMultilingualNeural",
                "+0%", "+0Hz"
            )

    def test_corrupted_text(self):
        for text in ["???", "\ufffd", "bad\x00text", ""]:
            with self.assertRaises(ValueError):
                validate_tts_request(
                    text, "hi-IN-MadhurNeural",
                    "+0%", "+0Hz"
                )

    def test_invalid_voice(self):
        with self.assertRaises(ValueError):
            validate_tts_request(
                "Test", "invalid voice", "+0%", "+0Hz"
            )

    def test_invalid_rate(self):
        with self.assertRaises(ValueError):
            validate_tts_request(
                "Test", "hi-IN-MadhurNeural",
                "+999%", "+0Hz"
            )

    def test_invalid_pitch(self):
        with self.assertRaises(ValueError):
            validate_tts_request(
                "Test", "hi-IN-MadhurNeural",
                "+0%", "invalid"
            )
