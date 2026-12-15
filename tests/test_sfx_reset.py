
import json
import sys
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".agents/skills/ai-documentary-studio"

sys.path.insert(0, str(SKILL / "scripts"))

from produce_documentary import reset_generated_sfx

class SfxResetTests(unittest.TestCase):

    def test_reset_preserves_original(self):
        with tempfile.TemporaryDirectory() as folder:
            source = ROOT / "tests/fixtures/synthetic-project"
            working = Path(folder) / "project"

            shutil.copytree(source, working)

            original = (source / "project.json").read_bytes()

            reset_generated_sfx(working)

            data = json.loads(
                (working / "project.json").read_text(
                    encoding="utf-8"
                )
            )

            self.assertEqual(data["audio"]["sfx"], [])
            self.assertNotIn(
                "transitionSfxPath", data["audio"]
            )

            self.assertEqual(
                original,
                (source / "project.json").read_bytes()
            )

    def test_reset_is_repeatable(self):
        with tempfile.TemporaryDirectory() as folder:
            working = Path(folder) / "project"

            shutil.copytree(
                ROOT / "tests/fixtures/synthetic-project", working
            )

            reset_generated_sfx(working)
            first = (working / "project.json").read_bytes()

            reset_generated_sfx(working)

            self.assertEqual(
                first,
                (working / "project.json").read_bytes()
            )
