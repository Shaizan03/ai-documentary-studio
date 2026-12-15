
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = (
    Path(__file__).resolve().parents[1] /
    ".agents/skills/ai-documentary-studio"
)

class MusicStyleTests(unittest.TestCase):

    def test_all_five_music_styles(self):
        styles = json.loads(
            (SKILL / "config/styles.json").read_text(encoding="utf-8")
        )

        self.assertEqual(len(styles), 5)
        hashes = set()

        with tempfile.TemporaryDirectory() as folder:
            for style, settings in styles.items():
                with self.subTest(style=style):
                    project = Path(folder) / style

                    shutil.copytree(
                        SKILL / "resources/template-vertical",
                        project
                    )

                    manifest = project / "project.json"

                    data = json.loads(
                        manifest.read_text(encoding="utf-8")
                    )

                    data["style"] = style

                    manifest.write_text(
                        json.dumps(data, ensure_ascii=False),
                        encoding="utf-8"
                    )

                    subprocess.run([
                        sys.executable,
                        str(SKILL / "scripts/generate_bgm.py"),
                        "--project", str(project)
                    ], check=True, timeout=120,
                       stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)

                    data = json.loads(
                        manifest.read_text(encoding="utf-8")
                    )

                    audio = project / data["audio"]["bgmPath"]

                    self.assertTrue(audio.is_file())
                    self.assertGreater(audio.stat().st_size, 0)

                    self.assertEqual(
                        data["audio"]["bgmVolume"],
                        settings["audio"]["bgmVolume"]
                    )

                    digest = hashlib.sha256(
                        audio.read_bytes()
                    ).hexdigest()

                    hashes.add(digest)

                    log = (project / "LICENSE_LOG.md").read_text(
                        encoding="utf-8"
                    )

                    self.assertIn(digest, log)
                    self.assertIn("PENDING_REVIEW", log)
                    self.assertIn("lavfi-aevalsrc:" + style, log)

                    duration = float(subprocess.check_output([
                        "ffprobe", "-v", "error",
                        "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", str(audio)
                    ], text=True, timeout=30).strip())

                    self.assertAlmostEqual(duration, 35, delta=0.2)

                    subprocess.run([
                        "ffmpeg", "-nostdin", "-v", "error",
                        "-xerror", "-i", str(audio),
                        "-f", "null", "NUL"
                    ], check=True, timeout=120)

                    print("STYLE INTEGRATION PASS:", style)

        self.assertEqual(len(hashes), 5)
