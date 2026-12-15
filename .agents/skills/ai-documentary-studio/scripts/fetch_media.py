#!/usr/bin/env python3
"""Search, download, optimize (<=720p@24fps), and license-log free media assets."""

import argparse
import ipaddress
import socket
import tempfile
import time
import html
import json
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from validate_project import safe_path, safe_id, validate_project
from license_evidence import register_asset


SKILL_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = SKILL_DIR / "config" / "studio.config.json"
USER_AGENT = "AI-Documentary-Studio/1.1 (local-educational-research; no-commercial-scraper)"


def strip_html(raw: str) -> str:
    clean = re.sub(r"<[^>]+>", "", raw or "")
    return html.unescape(re.sub(r"\s+", " ", clean)).strip()


def classify_license(license_str: str) -> tuple[str, str, str]:
    """Classify license claims without granting rights clearance."""
    raw = (license_str or "").strip()
    key = " ".join(raw.casefold().split())

    approved = {
        "cc0": ("CC0", "No"),
        "cc0 1.0": ("CC0", "No"),
        "public domain": ("Public Domain", "No"),
        "cc-by 4.0": ("CC-BY 4.0", "Yes"),
        "cc by 4.0": ("CC-BY 4.0", "Yes"),
        "cc-by 3.0": ("CC-BY 3.0", "Yes"),
        "cc by 3.0": ("CC-BY 3.0", "Yes"),
    }

    if key in approved:
        license_name, attribution = approved[key]
        return license_name, attribution, "PENDING_REVIEW"

    share_alike = {
        "cc-by-sa 3.0", "cc by-sa 3.0",
        "cc-by-sa 4.0", "cc by-sa 4.0",
    }

    if key in share_alike:
        return raw, "Yes (ShareAlike)", "WARNING_SHARE_ALIKE"

    return raw or "Unknown", "Yes", "UNVERIFIED_BLOCKER"


ALLOWED_HOSTS = frozenset({
    "commons.wikimedia.org",
    "upload.wikimedia.org",
    "images-api.nasa.gov",
    "images-assets.nasa.gov",
    "images.nasa.gov",
})

MAX_DOWNLOAD_BYTES = 25 * 1024 * 1024
MAX_JSON_BYTES = 4 * 1024 * 1024


def validate_url(url):
    if not isinstance(url, str) or not url:
        raise ValueError("Missing URL")
    if any(ord(c) < 32 or ord(c) == 127 for c in url):
        raise ValueError("Control characters in URL")
    if "\\" in url:
        raise ValueError("Backslash in URL")

    parsed = urllib.parse.urlsplit(url)

    if (
        parsed.scheme != "https"
        or parsed.hostname not in ALLOWED_HOSTS
        or parsed.username is not None
        or parsed.password is not None
        or parsed.port not in (None, 443)
    ):
        raise ValueError("Unapproved media URL")

    return url.replace(" ", "%20")


def validate_public_host(url):
    url = validate_url(url)
    host = urllib.parse.urlsplit(url).hostname
    addresses = socket.getaddrinfo(
        host, 443, type=socket.SOCK_STREAM
    )

    if not addresses:
        raise ValueError("Host resolution failed")

    for address in addresses:
        ip = ipaddress.ip_address(address[4][0])
        if not ip.is_global:
            raise ValueError("Non-public network destination")

    return url


class SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    max_redirections = 5
    max_repeats = 2

    def redirect_request(
        self, req, fp, code, msg, headers, newurl
    ):
        newurl = validate_public_host(newurl)
        return super().redirect_request(
            req, fp, code, msg, headers, newurl
        )


def open_remote(url, timeout):
    url = validate_public_host(url)
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        SafeRedirectHandler()
    )
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept-Encoding": "identity",
        }
    )
    response = opener.open(request, timeout=timeout)
    try:
        validate_url(response.geturl())
    except Exception:
        response.close()
        raise
    return response


def bounded_chunks(response, limit, seconds=120):
    declared = response.headers.get("Content-Length")

    if declared is not None:
        expected = int(declared)
        if expected < 0 or expected > limit:
            raise ValueError("Response exceeds size limit")
    else:
        expected = None

    deadline = time.monotonic() + seconds
    total = 0

    while True:
        if time.monotonic() > deadline:
            raise TimeoutError("Response time limit exceeded")

        chunk = response.read(65536)

        if not chunk:
            break

        total += len(chunk)

        if total > limit:
            raise ValueError("Response exceeds size limit")

        yield chunk

    if expected is not None and total != expected:
        raise ValueError("Incomplete response")

    if total == 0:
        raise ValueError("Empty response")


def http_get_json(url):
    with open_remote(url, timeout=20) as response:
        data = b"".join(
            bounded_chunks(response, MAX_JSON_BYTES)
        )

    result = json.loads(data.decode("utf-8"))

    if not isinstance(result, dict):
        raise ValueError("Invalid API response")

    return result


def search_wikimedia(query: str, media_type: str, limit: int) -> list[dict]:
    filetype = "bitmap" if media_type == "photo" else "video"
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "generator": "search",
            "gsrnamespace": "6",
            "gsrsearch": f"{query} filetype:{filetype}",
            "gsrlimit": str(min(20, max(limit * 2, 8))),
            "prop": "imageinfo",
            "iiprop": "url|mime|size|extmetadata",
            "iiurlwidth": "1280",
            "format": "json",
        }
    )
    data = http_get_json(f"https://commons.wikimedia.org/w/api.php?{params}")
    pages = (data.get("query") or {}).get("pages") or {}
    results = []
    for page in pages.values():
        infos = page.get("imageinfo") or []
        if not infos:
            continue
        info = infos[0]
        meta = info.get("extmetadata") or {}
        lic_raw = strip_html((meta.get("LicenseShortName") or {}).get("value", ""))
        artist = strip_html((meta.get("Artist") or {}).get("value", "")) or "Wikimedia Contributor"
        lic_norm, attr_req, status = classify_license(lic_raw)
        if status == "UNVERIFIED_BLOCKER":
            continue
        dl_url = info.get("thumburl") if (media_type == "photo" and info.get("thumburl")) else info.get("url")
        if not dl_url:
            continue
        results.append(
            {
                "source": "wikimedia_commons",
                "title": page.get("title", "").replace("File:", ""),
                "creator": artist[:120],
                "sourceUrl": info.get("descriptionurl") or dl_url,
                "downloadUrl": dl_url,
                "mime": info.get("mime", ""),
                "license": lic_norm,
                "attributionRequired": attr_req,
                "status": status,
            }
        )
        if len(results) >= limit:
            break
    return results


def normalize_nasa_url(url):
    parsed = urllib.parse.urlsplit(url)

    if (
        parsed.scheme == "http"
        and parsed.netloc.lower() == "images-assets.nasa.gov"
    ):
        url = urllib.parse.urlunsplit(
            parsed._replace(scheme="https")
        )

    return validate_url(url)


def search_nasa(query: str, media_type: str, limit: int) -> list[dict]:
    nasa_type = "image" if media_type == "photo" else "video"
    params = urllib.parse.urlencode({"q": query, "media_type": nasa_type})
    data = http_get_json(f"https://images-api.nasa.gov/search?{params}")
    items = (data.get("collection") or {}).get("items") or []
    results = []
    for item in items:
        dlist = item.get("data") or []
        if not dlist:
            continue
        meta = dlist[0]
        nasa_id = meta.get("nasa_id")
        if not nasa_id:
            continue
        dl_url = None
        try:
            manifest = http_get_json(f"https://images-api.nasa.gov/asset/{urllib.parse.quote(nasa_id)}")
            hrefs = [x.get("href", "") for x in (manifest.get("collection") or {}).get("items") or []]
            if nasa_type == "image":
                dl_url = next((h for h in hrefs if h.endswith(("~medium.jpg", "~large.jpg", ".jpg", ".png"))), None)
            else:
                dl_url = next((h for h in hrefs if h.endswith(("~medium.mp4", "~small.mp4", ".mp4"))), None)
        except Exception:  # noqa: BLE001
            continue
        if not dl_url:
            continue

        try:
            dl_url = normalize_nasa_url(dl_url)
        except ValueError:
            continue

        results.append(
            {
                "source": "nasa_images",
                "title": meta.get("title", nasa_id),
                "creator": meta.get("center") or "NASA (creator unconfirmed)",
                "sourceUrl": f"https://images.nasa.gov/details/{nasa_id}",
                "downloadUrl": dl_url,
                "mime": "image/jpeg" if nasa_type == "image" else "video/mp4",
                "license": "Pending rights review",
                "attributionRequired": "Yes",
                "status": "PENDING_REVIEW",
            }
        )
        if len(results) >= limit:
            break
    return results


def download_file(url, dest):
    dest = Path(dest)

    if dest.exists() or dest.is_symlink():
        raise FileExistsError("Download destination already exists")

    temporary = None

    try:
        with open_remote(url, timeout=30) as response:
            with tempfile.NamedTemporaryFile(
                mode="wb",
                prefix=".download-",
                suffix=".part",
                dir=dest.parent,
                delete=False,
            ) as output:
                temporary = Path(output.name)

                for chunk in bounded_chunks(
                    response, MAX_DOWNLOAD_BYTES
                ):
                    output.write(chunk)

        # Hard-link publication fails if the destination exists.
        # The temporary file is on the same filesystem.
        dest.hardlink_to(temporary)

    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def reject_reparse(path):
    if path.is_symlink():
        raise ValueError("Symbolic link rejected")

    if path.exists():
        attrs = getattr(path.lstat(), "st_file_attributes", 0)
        if attrs & 1024:
            raise ValueError("Reparse point rejected")


def media_destination(project, base, media_type):
    safe_id(base, "Media filename")

    if media_type not in ("photo", "video"):
        raise ValueError("Invalid media type")

    ext = ".jpg" if media_type == "photo" else ".mp4"

    for relative in ("assets", "assets/media"):
        reject_reparse(project / relative)

    relative = f"assets/media/{base}{ext}"
    reject_reparse(project / relative)

    dest = safe_path(project, relative, "Media destination")

    if dest.exists():
        raise FileExistsError("Media destination already exists")

    dest.parent.mkdir(parents=True, exist_ok=True)
    return dest


def run_media_command(cmd):
    result = subprocess.run(
        cmd, capture_output=True, text=True,
        check=False, timeout=120
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Media processing failed (exit {result.returncode}): "
            f"{result.stderr.strip()[:2000]}"
        )

    return result.stdout


MEDIA_FORMATS = "jpeg_pipe,png_pipe,webp_pipe,mov,matroska,webm"


def inspect_media(path):
    input_options = []

    with Path(path).open("rb") as source:
        signature = source.read(12)

    if signature.startswith(bytes.fromhex("FFD8FF")):
        input_options = ["-f", "jpeg_pipe"]
    elif signature.startswith(bytes.fromhex("89504E470D0A1A0A")):
        input_options = ["-f", "png_pipe"]
    elif signature[:4] == b"RIFF" and signature[8:12] == b"WEBP":
        input_options = ["-f", "webp_pipe"]

    result = run_media_command([
        "ffprobe", "-v", "error",
        "-protocol_whitelist", "file",
        "-format_whitelist", MEDIA_FORMATS,
        "-show_streams", "-show_format",
        "-of", "json", *input_options, str(path)
    ])

    data = json.loads(result)
    streams = [
        stream for stream in data.get("streams", [])
        if stream.get("codec_type") == "video"
    ]

    if len(streams) != 1:
        raise ValueError("Expected one visual stream")

    return streams[0], data.get("format", {})


def validate_optimized(path, media_type, cfg):
    from fractions import Fraction

    stream, info = inspect_media(path)

    if media_type == "photo":
        max_w = cfg["maxImageWidth"]
        max_h = cfg["maxImageHeight"]
        expected_codec = "mjpeg"
    else:
        max_w = cfg["maxVideoWidth"]
        max_h = cfg["maxVideoHeight"]
        expected_codec = "h264"

        duration = float(info.get("duration", 0))
        fps = float(Fraction(stream["r_frame_rate"]))

        if not 0 < duration <= cfg["maxVideoClipDurationSeconds"] + 0.15:
            raise ValueError("Invalid video duration")

        if not 0 < fps <= cfg["maxVideoFps"]:
            raise ValueError("Invalid video frame rate")

    if not (
        0 < stream["width"] <= max_w
        and 0 < stream["height"] <= max_h
    ):
        raise ValueError("Media dimensions exceed limits")

    if stream.get("codec_name") != expected_codec:
        raise ValueError("Unexpected output codec")

    run_media_command([
        "ffmpeg", "-nostdin", "-v", "error",
        "-xerror", "-protocol_whitelist", "file",
        "-format_whitelist", MEDIA_FORMATS,
        "-threads", "1",
        *(["-f", "jpeg_pipe"] if media_type == "photo" else []),
        "-i", str(path),
        "-map", "0:v:0", "-f", "null", "-"
    ])


def optimize_media(raw_path, out_path, media_type, media_cfg):
    raw_path = Path(raw_path)
    out_path = Path(out_path)

    reject_reparse(raw_path)
    reject_reparse(out_path)

    if out_path.exists():
        raise FileExistsError("Media destination already exists")

    if not raw_path.is_file():
        raise ValueError("Missing input media")

    if not 0 < raw_path.stat().st_size <= MAX_DOWNLOAD_BYTES:
        raise ValueError("Input media exceeds size limit")

    stream, info = inspect_media(raw_path)

    allowed = (
        {"mjpeg", "png", "webp"}
        if media_type == "photo"
        else {"h264", "hevc", "vp8", "vp9", "av1"}
    )

    if stream.get("codec_name") not in allowed:
        raise ValueError("Unsupported input media codec")

    if not (
        0 < stream["width"] <= 8192
        and 0 < stream["height"] <= 8192
        and stream["width"] * stream["height"] <= 40000000
    ):
        raise ValueError("Input dimensions exceed safety limit")

    with tempfile.TemporaryDirectory(
        prefix=".optimize-", dir=out_path.parent
    ) as folder:

        staged = Path(folder) / out_path.name

        cmd = [
            "ffmpeg", "-nostdin", "-v", "error",
            "-xerror", "-n",
            "-protocol_whitelist", "file",
        "-format_whitelist", MEDIA_FORMATS,
            "-threads", "1", "-filter_threads", "1",
            *(["-f", {
                "mjpeg": "jpeg_pipe",
                "png": "png_pipe",
                "webp": "webp_pipe"
            }[stream["codec_name"]]] if media_type == "photo" else []),
            "-i", str(raw_path),
            "-map", "0:v:0", "-an", "-sn", "-dn",
            "-map_metadata", "-1", "-map_chapters", "-1"
        ]

        if media_type == "photo":
            w = int(media_cfg["maxImageWidth"])
            h = int(media_cfg["maxImageHeight"])

            cmd += [
                "-vf",
                f"scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2",
                "-frames:v", "1",
                "-c:v", "mjpeg", "-q:v", "3"
            ]
        else:
            w = int(media_cfg["maxVideoWidth"])
            h = int(media_cfg["maxVideoHeight"])
            fps = int(media_cfg["maxVideoFps"])
            duration = int(media_cfg["maxVideoClipDurationSeconds"])

            cmd += [
                "-t", str(duration),
                "-vf",
                f"scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,fps={fps}",
                "-c:v", "libx264",
                "-threads", "1",
                "-pix_fmt", "yuv420p", "-crf", "20"
            ]

        run_media_command(cmd + [str(staged)])
        validate_optimized(staged, media_type, media_cfg)

        out_path.hardlink_to(staged)

    return out_path


def append_license_entry(
    license_log, rel_path, title, creator,
    source_url, lic, attr_req, status
):
    register_asset(
        license_log.parent,
        rel_path,
        title,
        creator,
        source_url,
        lic,
        attr_req,
        status,
        provenance="external"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Search and download draft media requiring rights review.")
    parser.add_argument("--project", required=True, help="Target project folder")
    parser.add_argument("--query", help="Search query (required unless --register-local is used)")
    parser.add_argument("--source", choices=["wikimedia", "nasa"], default="wikimedia")
    parser.add_argument("--type", choices=["photo", "video"], default="photo")
    parser.add_argument("--limit", type=int, default=3, help="Max search results")
    parser.add_argument("--download-index", type=int, default=None, help="1-based search result index to download")
    parser.add_argument("--filename", default=None, help="Output base filename inside assets/media/")
    parser.add_argument("--register-local", default=None, help="Register & optimize a manually downloaded local file")
    parser.add_argument("--title", default="Licensed Stock Asset")
    parser.add_argument("--creator", default="Unknown Creator")
    parser.add_argument("--url", default="")
    parser.add_argument("--license", default="Unknown")
    args = parser.parse_args()

    supplied_project = Path(args.project).absolute()
    reject_reparse(supplied_project)
    project_dir = supplied_project.resolve()

    if project_dir.name.casefold() == "documentary-demo":
        raise ValueError("Protected demo project")

    validate_project(project_dir, stage="draft")
    reject_reparse(project_dir / "LICENSE_LOG.md")
    license_log = safe_path(
        project_dir, "LICENSE_LOG.md", "License log", True
    )

    if not 1 <= args.limit <= 10:
        raise ValueError("Search limit must be 1 to 10")
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    media_cfg = config["media"]

    if args.register_local:
        src = Path(args.register_local).absolute()
        reject_reparse(src)
        src = src.resolve()

        if not src.is_file():
            raise ValueError("Local media file not found")

        base = args.filename or re.sub(
            r"[^a-zA-Z0-9_-]+", "-", src.stem.lower()
        ).strip("-")[:40]

        dest = media_destination(project_dir, base, args.type)
        optimize_media(src, dest, args.type, media_cfg)
        lic_norm, attr_req, status = classify_license(args.license)
        rel = f"assets/media/{dest.name}"
        append_license_entry(license_log, rel, args.title, args.creator, args.url or "local-file", lic_norm, attr_req, status)
        print(f"Optimized & logged: {rel} [{status}]")
        return 0

    if not args.query:
        print("ERROR: --query is required when not using --register-local.", file=sys.stderr)
        return 1

    results = search_wikimedia(args.query, args.type, args.limit) if args.source == "wikimedia" else search_nasa(args.query, args.type, args.limit)
    if not results:
        print("No supported license candidates found for that query.")
        return 0

    for idx, item in enumerate(results, start=1):
        print(f"[{idx}] {item['title']} | {item['license']} | {item['status']}")
        print(f"    Creator: {item['creator']}")
        print(f"    Source : {item['sourceUrl']}")

    if args.download_index is not None:
        if args.download_index < 1 or args.download_index > len(results):
            print("ERROR: --download-index out of range.", file=sys.stderr)
            return 1
        chosen = results[args.download_index - 1]
        ext = ".jpg" if args.type == "photo" else ".mp4"
        slug = args.filename or re.sub(r"[^a-zA-Z0-9_-]+", "-", chosen["title"].lower()).strip("-")[:40]
        final_dest = media_destination(
            project_dir, slug, args.type
        )

        with tempfile.TemporaryDirectory(
            prefix=".media-", dir=final_dest.parent
        ) as folder:
            raw_tmp = Path(folder) / "download.bin"
            download_file(chosen["downloadUrl"], raw_tmp)
            optimize_media(
                raw_tmp, final_dest, args.type, media_cfg
            )

        rel = f"assets/media/{final_dest.name}"
        append_license_entry(
            license_log,
            rel,
            chosen["title"],
            chosen["creator"],
            chosen["sourceUrl"],
            chosen["license"],
            chosen["attributionRequired"],
            chosen["status"],
        )
        print(f"Saved 720p-safe asset: {rel} (status={chosen['status']})")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, RuntimeError,
            subprocess.SubprocessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
