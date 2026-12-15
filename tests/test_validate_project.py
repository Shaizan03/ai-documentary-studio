import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(
    ROOT / ".agents" / "skills" /
    "ai-documentary-studio" / "scripts"
))

from validate_project import (
    validate_project,
    ValidationError,
    safe_path,
)


class ProjectValidationTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

        (self.root / "scene.html").write_text(
            "<html></html>", encoding="utf-8"
        )

        self.data = {
            "id": "test-project",
            "title": "Validation Test",
            "style": "cinematic",
            "language": "en",
            "video": {
                "width": 720,
                "height": 1280,
                "fps": 24,
                "aspectRatio": "9:16",
                "maxDurationSeconds": 35
            },
            "audio": {},
            "scenes": [{
                "id": "scene-1",
                "composition": "scene.html",
                "start": 0,
                "duration": 10,
                "narration": "",
                "variables": {}
            }]
        }

    def save(self):
        (self.root / "project.json").write_text(
            json.dumps(self.data),
            encoding="utf-8"
        )

    def check(self, stage="draft"):
        self.save()
        return validate_project(self.root, stage)

    def reject(self, stage="draft"):
        with self.assertRaises(ValidationError):
            self.check(stage)

    def test_valid_vertical(self):
        self.check()

    def test_valid_landscape(self):
        self.data["video"].update(
            width=1280, height=720,
            aspectRatio="16:9"
        )
        self.check()

    def test_legacy_missing_style(self):
        del self.data["style"]
        self.check()

    def test_all_styles(self):
        for style in (
            "cinematic", "historical",
            "investigative", "educational",
            "modern_infographic"
        ):
            with self.subTest(style=style):
                self.data["style"] = style
                self.check()

    def test_all_languages(self):
        for language in ("en", "hi", "hinglish"):
            with self.subTest(language=language):
                self.data["language"] = language
                self.check()

    def test_unknown_style(self):
        self.data["style"] = "unknown"
        self.reject()

    def test_null_style(self):
        self.data["style"] = None
        self.reject()

    def test_unknown_language(self):
        self.data["language"] = "unknown"
        self.reject()

    def test_invalid_dimensions(self):
        self.data["video"]["width"] = 1920
        self.reject()

    def test_invalid_fps(self):
        self.data["video"]["fps"] = 60
        self.reject()

    def test_wrong_aspect_ratio(self):
        self.data["video"]["aspectRatio"] = "16:9"
        self.reject()

    def test_duration_limit(self):
        self.data["scenes"][0]["duration"] = 36
        self.reject()

    def test_exact_duration_limit(self):
        self.data["scenes"][0]["duration"] = 35
        self.check()

    def test_negative_duration(self):
        self.data["scenes"][0]["duration"] = -1
        self.reject()

    def test_nan_duration(self):
        self.data["scenes"][0]["duration"] = float("nan")
        self.reject()

    def test_duplicate_scene(self):
        scene = self.data["scenes"][0].copy()
        scene["start"] = 10
        self.data["scenes"].append(scene)
        self.reject()

    def test_scene_overlap(self):
        scene = self.data["scenes"][0].copy()
        scene.update(id="scene-2", start=5)
        self.data["scenes"].append(scene)
        self.reject()

    def test_scene_gap(self):
        scene = self.data["scenes"][0].copy()
        scene.update(id="scene-2", start=15)
        self.data["scenes"].append(scene)
        self.reject()

    def test_unsafe_scene_id(self):
        self.data["scenes"][0]["id"] = "../escape"
        self.reject()

    def test_missing_composition(self):
        self.data["scenes"][0]["composition"] = "missing.html"
        self.reject()

    def test_path_traversal(self):
        for path in ("../escape.txt", r"..\escape.txt"):
            with self.subTest(path=path):
                with self.assertRaises(ValidationError):
                    safe_path(self.root, path, "test")

    def test_absolute_paths(self):
        for path in (
            "/outside.txt",
            r"C:\outside.txt",
            r"\\server\share\file.txt"
        ):
            with self.subTest(path=path):
                with self.assertRaises(ValidationError):
                    safe_path(self.root, path, "test")

    def test_reserved_windows_path(self):
        with self.assertRaises(ValidationError):
            safe_path(self.root, "CON.txt", "test")

    def test_draft_without_narration_audio(self):
        self.data["scenes"][0]["narration"] = "Test voice"
        self.check("draft")

    def test_render_without_narration_audio(self):
        self.data["scenes"][0]["narration"] = "Test voice"
        self.reject("render")

    def test_render_missing_audio_file(self):
        self.data["scenes"][0].update(
            narration="Test voice",
            audioPath="missing.mp3"
        )
        self.reject("render")

    def test_invalid_audio_gain(self):
        self.data["audio"]["bgmVolume"] = 2
        self.reject()

    def test_total_duration_mismatch(self):
        self.data["totalDuration"] = 20
        self.reject()

    def test_malformed_json(self):
        (self.root / "project.json").write_text(
            "{invalid", encoding="utf-8"
        )
        with self.assertRaises(json.JSONDecodeError):
            validate_project(self.root)


if __name__ == "__main__":
    unittest.main()
