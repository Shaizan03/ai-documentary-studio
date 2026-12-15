import argparse
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / ".agents/skills/ai-documentary-studio/scripts"
sys.path.insert(0, str(SCRIPTS))

import produce_documentary as studio


class ProductionTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name) / "test-project"
        self.project.mkdir()

        for name in (
            "index.html", "scene.html",
            "sources.md", "LICENSE_LOG.md"
        ):
            (self.project / name).write_text(
                "Test fixture", encoding="utf-8"
            )

        self.data = {
            "id": "test-project",
            "title": "Production Test",
            "language": "en",
            "style": "cinematic",
            "video": {
                "width": 720,
                "height": 1280,
                "fps": 24,
                "aspectRatio": "9:16",
                "maxDurationSeconds": 35
            },
            "audio": {},
            "scenes": [{
                "id": "scene-01",
                "composition": "scene.html",
                "start": 0,
                "duration": 10,
                "narration": "Test narration",
                "variables": {}
            }]
        }
        self.save()

    def save(self):
        studio.write_json(
            self.project / "project.json", self.data
        )

    def args(self, **changes):
        values = dict(
            project=str(self.project),
            output_name="test.mp4",
            quality="looks",
            dry_run=True,
            no_bgm=False,
            no_sfx=False,
        )
        values.update(changes)
        return argparse.Namespace(**values)

    def test_valid_output_name(self):
        self.assertEqual(
            studio.output_filename("video-01.mp4"),
            "video-01.mp4"
        )

    def test_unsafe_output_names(self):
        for name in (
            "../video.mp4", "CON.mp4",
            "video.exe", "folder/video.mp4"
        ):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    studio.output_filename(name)

    def test_dry_run_preserves_files(self):
        before = {
            p.name: p.read_bytes()
            for p in self.project.iterdir()
        }

        with patch.object(studio.subprocess, "run") as run:
            self.assertEqual(studio.produce(self.args()), 0)
            run.assert_not_called()

        after = {
            p.name: p.read_bytes()
            for p in self.project.iterdir()
        }

        self.assertEqual(before, after)
        self.assertFalse(
            self.project.with_name(
                "test-project-produced"
            ).exists()
        )

    def test_existing_destination_rejected(self):
        self.project.with_name(
            "test-project-produced"
        ).mkdir()

        with self.assertRaises(ValueError):
            studio.produce(self.args())

    def test_missing_media_rejected(self):
        self.data["scenes"][0]["variables"] = {
            "mediaPath": "assets/missing.jpg"
        }
        self.save()

        with self.assertRaises(ValueError):
            studio.preflight(self.project)

    def test_excess_duration_rejected(self):
        self.data["scenes"][0]["duration"] = 40
        self.save()

        with self.assertRaises(ValueError):
            studio.preflight(self.project)

    def test_disable_optional_audio(self):
        self.data["audio"] = {
            "bgmPath": "assets/music.mp3",
            "transitionSfxPath": "assets/whoosh.mp3",
            "sfx": [{
                "path": "assets/hit.mp3",
                "start": 0,
                "volume": 0.2
            }]
        }
        self.save()

        studio.configure_audio(self.project, True, True)

        audio = json.loads(
            (self.project / "project.json").read_text(
                encoding="utf-8"
            )
        )["audio"]

        self.assertNotIn("bgmPath", audio)
        self.assertNotIn("transitionSfxPath", audio)
        self.assertEqual(audio["sfx"], [])

    def test_sfx_scheduling(self):
        folder = self.project / "assets/audio/sfx"
        folder.mkdir(parents=True)

        for name in (
            "reveal_hit.mp3",
            "transition_whoosh.mp3"
        ):
            (folder / name).write_bytes(b"mock audio")

        second = dict(self.data["scenes"][0])
        second.update(id="scene-02", start=10)
        self.data["scenes"].append(second)
        self.save()

        studio.configure_audio(self.project, False, False)

        data = studio.validate_project(self.project)
        effects = data["audio"]["sfx"]

        self.assertEqual(len(effects), 2)
        self.assertEqual(effects[0]["start"], 0.2)
        self.assertEqual(effects[1]["start"], 10)

    def test_failed_stage_raises(self):
        report = {"stages": []}

        with patch.object(studio.subprocess, "run") as run:
            run.return_value.returncode = 2

            with self.assertRaises(RuntimeError):
                studio.run_stage(
                    "Test stage", ["mock"], report
                )

        self.assertEqual(
            report["stages"][0]["exitCode"], 2
        )

    def test_license_blocker_allows_draft(self):
        report = {"stages": []}

        with patch.object(studio.subprocess, "run") as run:
            run.return_value.returncode = 1

            result = studio.run_stage(
                "License review", ["mock"], report,
                allow_blocked=True
            )

        self.assertEqual(result, 1)

    def test_pipeline_stops_after_failure(self):
        with patch.object(
            studio.shutil, "which",
            return_value="powershell.exe"
        ), patch.object(
            studio, "run_stage",
            side_effect=RuntimeError("Simulated failure")
        ) as stage:

            with self.assertRaises(RuntimeError):
                studio.produce(self.args(dry_run=False))

            self.assertEqual(stage.call_count, 1)

        self.assertTrue(self.project.exists())
        self.assertFalse(
            self.project.with_name(
                "test-project-produced"
            ).exists()
        )

        recovery = list(self.project.parent.glob(
            ".studio-production-*"
        ))
        self.assertEqual(len(recovery), 1)
        self.assertTrue(
            (recovery[0] / "project" / "project.json").is_file()
        )



    def test_finalize_success(self):
        working = self.project
        destination = working.with_name("finished")

        studio.finalize_project(working, destination)

        self.assertTrue(destination.is_dir())
        self.assertFalse(working.exists())

    def test_finalize_temporary_lock(self):
        from unittest.mock import Mock

        working = Mock()
        destination = Mock()
        destination.exists.return_value = False

        error = OSError("Simulated Windows lock")
        error.winerror = 32

        working.rename.side_effect = [error, None]

        with patch.object(studio.time, "sleep") as sleep:
            studio.finalize_project(working, destination)

        self.assertEqual(working.rename.call_count, 2)
        sleep.assert_called_once_with(2)

    def test_finalize_persistent_lock(self):
        from unittest.mock import Mock

        working = Mock()
        destination = Mock()
        destination.exists.return_value = False

        error = OSError("Persistent Windows lock")
        error.winerror = 32
        working.rename.side_effect = error

        with patch.object(studio.time, "sleep"):
            with self.assertRaisesRegex(
                RuntimeError, "Recover files from"
            ):
                studio.finalize_project(working, destination)

        self.assertEqual(working.rename.call_count, 16)

    def test_finalize_destination_exists(self):
        destination = self.project.with_name("finished")
        destination.mkdir()

        marker = destination / "existing.txt"
        marker.write_text("Preserve me", encoding="utf-8")

        with self.assertRaises(RuntimeError):
            studio.finalize_project(
                self.project, destination
            )

        self.assertTrue(self.project.exists())
        self.assertEqual(
            marker.read_text(encoding="utf-8"),
            "Preserve me"
        )


if __name__ == "__main__":
    unittest.main()
