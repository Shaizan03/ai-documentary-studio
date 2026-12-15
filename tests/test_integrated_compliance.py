
import json
import shutil
import subprocess
import sys
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]

SCRIPTS = (
    ROOT / ".agents/skills/ai-documentary-studio/scripts"
)

sys.path.insert(0, str(SCRIPTS))

import produce_documentary as producer


class IntegratedComplianceTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)

        cls.project = Path(cls.temp.name) / "project"

        shutil.copytree(
            ROOT / "tests/fixtures/synthetic-project",
            cls.project,
            ignore=shutil.ignore_patterns(
                "renders", "exports",
                "node_modules", "__pycache__"
            )
        )

        cls.report = producer.assess_compliance(cls.project)

        subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "export_metadata.py"),
                "--project", str(cls.project)
            ],
            check=True,
            timeout=60,
            capture_output=True
        )

        exports = cls.project / "exports"

        cls.youtube = json.loads(
            (exports / "youtube_metadata.json").read_text(
                encoding="utf-8"
            )
        )

        cls.instagram = json.loads(
            (exports / "instagram_metadata.json").read_text(
                encoding="utf-8"
            )
        )

    def test_publication_remains_blocked(self):
        self.assertFalse(self.report["commercialReady"])
        self.assertTrue(self.report["humanReviewRequired"])
        self.assertEqual(
            self.report["publicationStatus"],
            "BLOCKED_PENDING_REVIEW"
        )

    def test_research_blockers_present(self):
        self.assertTrue(self.report["research"]["blockers"])

    def test_license_blockers_present(self):
        self.assertTrue(self.report["licensing"]["blockers"])

    def test_voice_warning_preserved(self):
        self.assertTrue(self.report["licensing"]["warnings"])

    def test_youtube_consistency(self):
        for key in ("research", "licensing"):
            self.assertEqual(
                self.youtube[key], self.report[key]
            )

    def test_instagram_consistency(self):
        for key in ("research", "licensing"):
            self.assertEqual(
                self.instagram[key], self.report[key]
            )

    def test_no_temporary_project_field(self):
        self.assertNotIn(
            "project", self.report["licensing"]
        )

    def test_review_status_in_both_exports(self):
        for data in (self.youtube, self.instagram):
            self.assertEqual(
                data["publicationStatus"],
                "BLOCKED_PENDING_REVIEW"
            )

    def test_license_blocker_allows_draft(self):
        report = {"stages": []}

        with patch.object(
            producer.subprocess, "run",
            return_value=subprocess.CompletedProcess([], 1)
        ):
            result = producer.run_stage(
                "License review", [], report,
                allow_blocked=True
            )

        self.assertEqual(result, 1)

    def test_assessment_error_stops_production(self):
        with patch.object(
            producer.subprocess, "run",
            return_value=subprocess.CompletedProcess([], 2)
        ):
            with self.assertRaises(RuntimeError):
                producer.run_stage(
                    "License review", [], {"stages": []},
                    allow_blocked=True
                )

    def test_normal_stage_failure_stops_production(self):
        with patch.object(
            producer.subprocess, "run",
            return_value=subprocess.CompletedProcess([], 1)
        ):
            with self.assertRaises(RuntimeError):
                producer.run_stage(
                    "Render", [], {"stages": []}
                )


if __name__ == "__main__":
    unittest.main()
