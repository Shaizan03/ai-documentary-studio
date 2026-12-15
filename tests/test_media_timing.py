
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1]
        / ".agents/skills/ai-documentary-studio/scripts")
)

from validate_project import (
    validate_media_options,
    validate_footage_interval,
    validate_footage_file
)


class MediaTimingTests(unittest.TestCase):

    def test_default_options(self):
        validate_media_options({})

    def test_valid_video_options(self):
        validate_media_options({
            "mediaType": "video",
            "mediaFit": "cover",
            "mediaStart": 2
        })

    def test_invalid_type(self):
        with self.assertRaises(ValueError):
            validate_media_options({"mediaType": "gif"})

    def test_invalid_fit(self):
        with self.assertRaises(ValueError):
            validate_media_options({"mediaFit": "stretch"})

    def test_negative_offset(self):
        with self.assertRaises(ValueError):
            validate_media_options({
                "mediaType": "video",
                "mediaStart": -1
            })

    def test_photo_offset(self):
        with self.assertRaises(ValueError):
            validate_media_options({"mediaStart": 1})

    def test_invalid_zoom(self):
        with self.assertRaises(ValueError):
            validate_media_options({"kenBurnsScale": 2})

    def test_boolean_offset(self):
        with self.assertRaises(ValueError):
            validate_media_options({"mediaStart": True})

    def test_valid_interval(self):
        validate_footage_interval(10, 2, 5)

    def test_exact_interval(self):
        validate_footage_interval(10, 2, 8)

    def test_short_footage(self):
        with self.assertRaises(ValueError):
            validate_footage_interval(5, 1, 5)

    def test_nonfinite_duration(self):
        with self.assertRaises(ValueError):
            validate_footage_interval(float("inf"), 0, 5)

    def test_zero_duration(self):
        with self.assertRaises(ValueError):
            validate_footage_interval(10, 0, 0)

    @patch("subprocess.run")
    def test_probe_valid_video(self, run):
        run.return_value.stdout = (
            '{"streams":[{"duration":"8.000"}]}'
        )
        validate_footage_file(Path("sample.mp4"), 1, 5)

    @patch("subprocess.run")
    def test_probe_missing_stream(self, run):
        run.return_value.stdout = '{"streams":[]}'
        with self.assertRaises(ValueError):
            validate_footage_file(Path("sample.mp4"), 0, 5)

    @patch("subprocess.run")
    def test_probe_failure(self, run):
        run.side_effect = OSError("FFprobe unavailable")
        with self.assertRaises(ValueError):
            validate_footage_file(Path("sample.mp4"), 0, 5)


if __name__ == "__main__":
    unittest.main()
