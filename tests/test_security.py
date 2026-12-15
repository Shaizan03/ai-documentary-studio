import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1]
        / ".agents/skills/ai-documentary-studio/scripts")
)

import fetch_media as media


class Response(io.BytesIO):
    def __init__(self, data, length=None):
        super().__init__(data)
        self.headers = {}
        if length is not None:
            self.headers["Content-Length"] = str(length)


class DownloadSecurityTests(unittest.TestCase):

    def test_allowed_https(self):
        url = "https://upload.wikimedia.org/test.jpg"
        self.assertEqual(media.validate_url(url), url)

    def test_unsafe_urls(self):
        for url in (
            "http://upload.wikimedia.org/test.jpg",
            "https://localhost/test",
            "https://127.0.0.1/test",
            "file:///C:/Windows/test",
            "https://upload.wikimedia.org.evil.test/test",
            "https://user@upload.wikimedia.org/test",
            "https://upload.wikimedia.org:8080/test",
        ):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    media.validate_url(url)

    def test_private_dns_destination(self):
        addresses = [
            (2, 1, 6, "", ("127.0.0.1", 443))
        ]
        with patch.object(
            media.socket, "getaddrinfo",
            return_value=addresses
        ):
            with self.assertRaises(ValueError):
                media.validate_public_host(
                    "https://upload.wikimedia.org/test"
                )

    def test_declared_size_limit(self):
        with self.assertRaises(ValueError):
            list(media.bounded_chunks(
                Response(b"abc", 100), 10
            ))

    def test_stream_size_limit(self):
        with self.assertRaises(ValueError):
            list(media.bounded_chunks(
                Response(b"123456789"), 5
            ))

    def test_truncated_response(self):
        with self.assertRaises(ValueError):
            list(media.bounded_chunks(
                Response(b"abc", 5), 10
            ))

    def test_empty_response(self):
        with self.assertRaises(ValueError):
            list(media.bounded_chunks(
                Response(b""), 10
            ))

    def test_successful_download(self):
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "test.jpg"

            with patch.object(
                media, "open_remote",
                return_value=Response(b"abc", 3)
            ):
                media.download_file("mock", dest)

            self.assertEqual(dest.read_bytes(), b"abc")
            self.assertEqual(len(list(Path(folder).iterdir())), 1)

    def test_failed_download_cleanup(self):
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "test.jpg"

            with patch.object(
                media, "open_remote",
                return_value=Response(b"abc", 10)
            ):
                with self.assertRaises(ValueError):
                    media.download_file("mock", dest)

            self.assertEqual(list(Path(folder).iterdir()), [])

    def test_existing_file_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "test.jpg"
            dest.write_bytes(b"original")

            with self.assertRaises(FileExistsError):
                media.download_file("mock", dest)

            self.assertEqual(dest.read_bytes(), b"original")

    def test_interrupted_download(self):
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "test.jpg"
            response = Response(b"abc")
            response.read = lambda n: (_ for _ in ()).throw(
                OSError("Simulated network interruption")
            )

            with patch.object(
                media, "open_remote", return_value=response
            ):
                with self.assertRaises(OSError):
                    media.download_file("mock", dest)

            self.assertEqual(list(Path(folder).iterdir()), [])




class MediaSecurityTests(unittest.TestCase):

    def test_unsafe_filenames(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)

            for name in (
                "../escape", "a/b", "a\\b",
                "CON", "NUL", "bad:name", ""
            ):
                with self.subTest(name=name):
                    with self.assertRaises(ValueError):
                        media.media_destination(
                            root, name, "photo"
                        )

    def test_safe_destination(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            dest = media.media_destination(
                root, "safe-photo", "photo"
            )
            self.assertEqual(
                dest, root / "assets/media/safe-photo.jpg"
            )

    def test_existing_media_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            dest = media.media_destination(
                root, "existing", "photo"
            )
            dest.write_bytes(b"original")

            with self.assertRaises(FileExistsError):
                media.media_destination(
                    root, "existing", "photo"
                )

            self.assertEqual(dest.read_bytes(), b"original")

    def test_conversion_timeout(self):
        import subprocess

        with patch.object(
            media.subprocess, "run",
            side_effect=subprocess.TimeoutExpired(
                "ffmpeg", 120
            )
        ):
            with self.assertRaises(subprocess.TimeoutExpired):
                media.run_media_command(["ffmpeg"])

    def test_conversion_failure(self):
        import subprocess

        with patch.object(
            media.subprocess, "run",
            return_value=subprocess.CompletedProcess(
                ["ffmpeg"], 1, "", "failure"
            )
        ):
            with self.assertRaises(RuntimeError):
                media.run_media_command(["ffmpeg"])

    def test_invalid_input_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            src = root / "invalid.jpg"
            dest = root / "output.jpg"
            src.write_bytes(b"not a valid photograph")

            with self.assertRaises(
                (ValueError, RuntimeError)
            ):
                media.optimize_media(
                    src, dest, "photo",
                    {"maxImageWidth": 1280,
                     "maxImageHeight": 720}
                )

            self.assertFalse(dest.exists())
            self.assertEqual(
                src.read_bytes(),
                b"not a valid photograph"
            )

    def test_oversized_dimensions_rejected(self):
        with patch.object(
            media, "inspect_media",
            return_value=(
                {"width": 1280, "height": 1000,
                 "codec_name": "mjpeg"}, {}
            )
        ):
            with self.assertRaises(ValueError):
                media.validate_optimized(
                    Path("mock.jpg"), "photo",
                    {"maxImageWidth": 1280,
                     "maxImageHeight": 720}
                )

    def test_real_portrait_conversion(self):
        import subprocess
        import hashlib

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            src = root / "portrait.png"
            dest = root / "optimized.jpg"

            subprocess.run([
                "ffmpeg", "-nostdin", "-v", "error",
                "-f", "lavfi", "-i",
                "color=c=blue:s=900x1600",
                "-frames:v", "1",
                "-threads", "1", str(src)
            ], check=True, timeout=60)

            before = hashlib.sha256(
                src.read_bytes()
            ).hexdigest()

            cfg = {
                "maxImageWidth": 1280,
                "maxImageHeight": 720
            }

            media.optimize_media(
                src, dest, "photo", cfg
            )

            self.assertTrue(dest.is_file())

            stream, _ = media.inspect_media(dest)

            self.assertLessEqual(stream["width"], 1280)
            self.assertLessEqual(stream["height"], 720)
            self.assertEqual(stream["codec_name"], "mjpeg")

            self.assertEqual(
                hashlib.sha256(src.read_bytes()).hexdigest(),
                before
            )

            print(
                "Real portrait conversion:",
                stream["width"], "x", stream["height"]
            )

    def test_real_video_conversion(self):
        import subprocess

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            src = root / "input.mp4"
            dest = root / "optimized.mp4"

            subprocess.run([
                "ffmpeg", "-nostdin", "-v", "error",
                "-f", "lavfi", "-i",
                "testsrc2=size=640x360:rate=30",
                "-t", "2",
                "-c:v", "libx264",
                "-threads", "1",
                "-pix_fmt", "yuv420p",
                str(src)
            ], check=True, timeout=60)

            cfg = {
                "maxVideoWidth": 1280,
                "maxVideoHeight": 720,
                "maxVideoFps": 24,
                "maxVideoClipDurationSeconds": 1
            }

            media.optimize_media(
                src, dest, "video", cfg
            )

            stream, info = media.inspect_media(dest)

            self.assertEqual(stream["codec_name"], "h264")
            self.assertEqual(stream["r_frame_rate"], "24/1")
            self.assertLessEqual(
                float(info["duration"]), 1.15
            )
            self.assertTrue(src.exists())

            print(
                "Real video conversion:",
                stream["width"], "x", stream["height"],
                stream["r_frame_rate"],
                "duration:", info["duration"]
            )




class NasaUrlTests(unittest.TestCase):

    def test_legacy_nasa_url_upgraded(self):
        self.assertEqual(
            media.normalize_nasa_url(
                "http://images-assets.nasa.gov/image/test.jpg"
            ),
            "https://images-assets.nasa.gov/image/test.jpg"
        )

    def test_https_nasa_url_preserved(self):
        url = "https://images-assets.nasa.gov/image/test.jpg"
        self.assertEqual(media.normalize_nasa_url(url), url)

    def test_unsafe_http_urls_rejected(self):
        for url in (
            "http://example.com/test.jpg",
            "http://127.0.0.1/test.jpg",
            "http://images-assets.nasa.gov.evil.com/test.jpg",
            "http://images-assets.nasa.gov:8080/test.jpg",
            "http://user@images-assets.nasa.gov/test.jpg"
        ):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    media.normalize_nasa_url(url)


if __name__ == "__main__":
    unittest.main()
