
import math
import sys
import tempfile
import subprocess
import unittest
from pathlib import Path

sys.path.insert(0, str(
    Path(__file__).resolve().parents[1] /
    ".agents/skills/ai-documentary-studio/scripts"
))

from mix_audio import measure_loudness

class AudioLoudnessTests(unittest.TestCase):

    def measure_signal(self, source, filters=None):
        with tempfile.TemporaryDirectory() as folder:
            audio = Path(folder) / "test.wav"

            command = [
                "ffmpeg", "-nostdin", "-v", "error",
                "-f", "lavfi", "-i", source,
                "-t", "5", "-ar", "48000", "-ac", "2"
            ]

            if filters:
                command.extend(["-af", filters])

            command.append(str(audio))

            subprocess.run(
                command, check=True, timeout=60
            )

            return measure_loudness(audio)

    def test_measurable_signal(self):
        result = self.measure_signal(
            "sine=frequency=440:sample_rate=48000"
        )

        self.assertTrue(
            math.isfinite(result["integratedLUFS"])
        )

        self.assertTrue(
            math.isfinite(result["truePeakDBTP"])
        )

    def test_normalized_signal(self):
        result = self.measure_signal(
            "sine=frequency=440:sample_rate=48000",
            "loudnorm=I=-16:TP=-2:LRA=11"
        )

        self.assertAlmostEqual(
            result["integratedLUFS"], -16, delta=2
        )

        self.assertLessEqual(
            result["truePeakDBTP"], -1
        )

    def test_silence(self):
        result = self.measure_signal(
            "anullsrc=r=48000:cl=stereo"
        )

        self.assertIsNone(result["integratedLUFS"])
        self.assertIsNone(result["truePeakDBTP"])

    def test_missing_audio_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(subprocess.CalledProcessError):
                measure_loudness(
                    Path(folder) / "missing.wav"
                )
