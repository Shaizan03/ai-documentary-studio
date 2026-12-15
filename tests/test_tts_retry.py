
import asyncio
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, AsyncMock

sys.path.insert(0, str(
    Path(__file__).resolve().parents[1] /
    ".agents/skills/ai-documentary-studio/scripts"
))

import generate_tts as tts

class TtsRetryTests(unittest.TestCase):

    def invoke(self, output):
        return tts.synthesize_with_retry(
            "Test narration",
            "en-US-AndrewMultilingualNeural",
            "+0%",
            "+0Hz",
            output
        )

    def test_temporary_failure_recovers(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "test.mp3"

            with patch.object(
                tts, "synthesize_scene",
                new_callable=AsyncMock
            ) as synth, patch.object(tts.time, "sleep"):

                synth.side_effect = [
                    ConnectionError("Simulated network failure"),
                    []
                ]

                self.assertEqual(self.invoke(output), [])
                self.assertEqual(synth.await_count, 2)

    def test_timeout_recovers(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "test.mp3"

            with patch.object(
                tts, "synthesize_scene",
                new_callable=AsyncMock
            ) as synth, patch.object(tts.time, "sleep"):

                synth.side_effect = [
                    asyncio.TimeoutError(),
                    []
                ]

                self.assertEqual(self.invoke(output), [])
                self.assertEqual(synth.await_count, 2)

    def test_retry_exhaustion(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "test.mp3"

            with patch.object(
                tts, "synthesize_scene",
                new_callable=AsyncMock
            ) as synth, patch.object(tts.time, "sleep"):

                synth.side_effect = ConnectionError(
                    "Simulated persistent failure"
                )

                with self.assertRaises(RuntimeError):
                    self.invoke(output)

                self.assertEqual(synth.await_count, 3)

    def test_invalid_request_not_retried(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(
                tts, "synthesize_scene",
                new_callable=AsyncMock
            ) as synth:

                with self.assertRaises(ValueError):
                    tts.synthesize_with_retry(
                        "???",
                        "en-US-AndrewMultilingualNeural",
                        "+0%",
                        "+0Hz",
                        Path(folder) / "test.mp3"
                    )

                self.assertEqual(synth.await_count, 0)
