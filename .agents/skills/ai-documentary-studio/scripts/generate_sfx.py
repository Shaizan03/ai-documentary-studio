#!/usr/bin/env python3
"""Generate clean, procedural SFX requiring rights review with FFmpeg for transitions & animations."""

import argparse
import json
import subprocess
import sys
from pathlib import Path
from license_evidence import register_asset


def run_ffmpeg(cmd: list[str]) -> None:
    res = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=120)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg failed: {res.stderr.strip()}")


def append_sfx_license(
    license_log, rel_path, title
):
    register_asset(
        license_log.parent,
        rel_path,
        title,
        "Local FFmpeg Procedural Synthesis",
        "",
        "Self-generated",
        "No",
        "PENDING_REVIEW",
        provenance="procedural:generate_sfx.py:lavfi"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Synthesize procedural documentary SFX via FFmpeg.")
    parser.add_argument("--project", required=True, help="Target documentary project folder")
    parser.add_argument(
        "--link-project",
        action="store_true",
        help="Set transitionSfxPath in project.json to assets/audio/sfx/transition_whoosh.mp3",
    )
    args = parser.parse_args()

    project_dir = Path(args.project).resolve()
    sfx_dir = project_dir / "assets" / "audio" / "sfx"
    sfx_dir.mkdir(parents=True, exist_ok=True)
    license_log = project_dir / "LICENSE_LOG.md"

    whoosh = sfx_dir / "transition_whoosh.mp3"
    hit = sfx_dir / "reveal_hit.mp3"
    tick = sfx_dir / "chart_tick.mp3"

    # 1. Soft cinematic air whoosh (0.55s)
    run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "anoisesrc=d=0.55:c=pink:r=48000",
            "-af",
            "bandpass=f=420:width_type=h:w=520,afade=t=in:st=0:d=0.22,afade=t=out:st=0.24:d=0.31,volume=0.55",
            "-c:a",
            "libmp3lame",
            "-b:a",
            "128k",
            str(whoosh),
        ]
    )

    # 2. Subtle deep reveal pulse (0.45s)
    run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=72:duration=0.45:sample_rate=48000",
            "-af",
            "afade=t=in:st=0:d=0.03,afade=t=out:st=0.12:d=0.33,volume=0.45",
            "-c:a",
            "libmp3lame",
            "-b:a",
            "128k",
            str(hit),
        ]
    )

    # 3. Crisp UI/chart data tick (0.09s)
    run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=960:duration=0.09:sample_rate=48000",
            "-af",
            "afade=t=in:st=0:d=0.005,afade=t=out:st=0.02:d=0.07,volume=0.30",
            "-c:a",
            "libmp3lame",
            "-b:a",
            "128k",
            str(tick),
        ]
    )

    append_sfx_license(license_log, "assets/audio/sfx/transition_whoosh.mp3", "Procedural Transition Whoosh")
    append_sfx_license(license_log, "assets/audio/sfx/reveal_hit.mp3", "Procedural Reveal Sub-Hit")
    append_sfx_license(license_log, "assets/audio/sfx/chart_tick.mp3", "Procedural Chart/Data Tick")

    if args.link_project:
        manifest_path = project_dir / "project.json"
        if not manifest_path.exists():
            print(f"ERROR: project.json missing in {project_dir}", file=sys.stderr)
            return 1
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest.setdefault("audio", {})["transitionSfxPath"] = "assets/audio/sfx/transition_whoosh.mp3"
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("Generated procedural SFX with provenance in assets/audio/sfx/:")
    print(f"  - {whoosh.name}")
    print(f"  - {hit.name}")
    print(f"  - {tick.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
