#!/usr/bin/env python3
"""Sequential, isolated documentary draft production."""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path, PureWindowsPath

from validate_project import validate_project, safe_path
from validate_sources import assess_project_research
from verify_licenses import audit_project

SCRIPTS = Path(__file__).resolve().parent


def output_filename(value):
    import re
    if (
        not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9_-]{0,119}\.mp4", value
        )
        or PureWindowsPath(value).is_reserved()
    ):
        raise ValueError("Unsafe output filename")
    return value


def write_json(path, data):
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def preflight(project):
    data = validate_project(project, stage="draft")

    if project.name.lower() == "documentary-demo":
        raise ValueError("Protected demo project")

    for name in ("index.html", "sources.md", "LICENSE_LOG.md"):
        safe_path(project, name, name, True)

    for scene in data["scenes"]:
        media = scene.get("variables", {}).get("mediaPath")
        if media:
            safe_path(project, media, "Prepared media", True)

    for path in project.rglob("*"):
        if path.is_symlink() or (
            getattr(path.lstat(), "st_file_attributes", 0) & 1024
        ):
            raise ValueError("Linked project files are not supported")

    return data


def run_stage(name, command, report, allow_blocked=False):
    print(f"\n=== {name} ===", flush=True)
    started = time.monotonic()

    result = subprocess.run(
        command,
        check=False,
        timeout=1800,
    )

    report["stages"].append({
        "name": name,
        "exitCode": result.returncode,
        "seconds": round(time.monotonic() - started, 2),
    })

    if result.returncode != 0:
        if not (allow_blocked and result.returncode == 1):
            raise RuntimeError(
                f"{name} failed (exit {result.returncode})"
            )

    return result.returncode


def python_command(script, project, *extra):
    return [
        sys.executable,
        str(SCRIPTS / script),
        "--project",
        str(project),
        *extra,
    ]



def build_sfx_schedule(scenes, style_audio):
    schedule = []

    for index, scene in enumerate(scenes):
        composition = Path(scene["composition"]).name
        duration = scene["duration"]

        if index == 0:
            filename = "reveal_hit.mp3"
            offset = min(0.2, duration / 2)
            volume = 0.25

        elif composition == "scene-chart.html":
            filename = "chart_tick.mp3"
            offset = min(0.35, duration / 2)
            volume = 0.18

        elif composition == "scene-map.html":
            filename = style_audio["transitionSfx"]
            offset = 0
            volume = 0.18

        elif composition == "scene-timeline.html":
            filename = style_audio["animationSfx"]
            offset = min(0.2, duration / 2)
            volume = 0.15

        else:
            filename = style_audio["transitionSfx"]
            offset = 0
            volume = 0.20

        if filename not in {
            "reveal_hit.mp3",
            "transition_whoosh.mp3",
            "chart_tick.mp3"
        }:
            raise ValueError("Unsupported automatic sound effect")

        schedule.append({
            "path": "assets/audio/sfx/" + filename,
            "start": round(scene["start"] + offset, 3),
            "volume": volume
        })

    return schedule


def configure_audio(project, no_bgm, no_sfx):
    manifest = project / "project.json"
    data = validate_project(project, stage="draft")
    audio = data.setdefault("audio", {})

    if no_bgm:
        audio.pop("bgmPath", None)

    audio["sfx"] = []
    audio.pop("transitionSfxPath", None)

    if not no_sfx:
        styles = json.loads(
            (Path(__file__).resolve().parents[1] /
             "config/styles.json").read_text(encoding="utf-8")
        )

        style = data["style"]

        schedule = build_sfx_schedule(
            data["scenes"], styles[style]["audio"]
        )

        for cue in schedule:
            safe_path(project, cue["path"], "Scheduled SFX", True)

        audio["sfx"] = schedule

    write_json(manifest, data)


def finalize_project(working, destination):
    for attempt in range(16):
        if destination.exists():
            raise RuntimeError("Destination already exists")

        try:
            working.rename(destination)
            return
        except OSError as exc:
            if getattr(exc, "winerror", None) not in (5, 32, 33):
                raise

            if attempt == 15:
                raise RuntimeError(
                    f"Finalization blocked. Recover files from: {working}"
                ) from exc

            print(
                f"Windows directory lock; retry {attempt + 1}/15",
                flush=True,
            )
            time.sleep(2)



def assess_compliance(project):
    research = assess_project_research(project)
    licensing = audit_project(project)
    licensing.pop("project", None)

    return {
        "research": research,
        "licensing": licensing,
        "humanReviewRequired": True,
        "publicationStatus": "BLOCKED_PENDING_REVIEW",
        "commercialReady": False,
    }



def reset_generated_sfx(project):
    manifest = validate_project(project, stage="draft")
    manifest["audio"]["sfx"] = []
    manifest["audio"].pop("transitionSfxPath", None)
    write_json(project / "project.json", manifest)


def produce(args):
    project = Path(args.project).resolve()
    filename = output_filename(args.output_name)
    preflight(project)

    destination = project.with_name(project.name + "-produced")

    if destination.exists():
        raise ValueError(
            f"Output project already exists: {destination}"
        )

    stages = ["Narration"]
    if not args.no_bgm:
        stages.append("Background music")
    if not args.no_sfx:
        stages.append("Sound effects")

    stages += [
        "Audio scheduling",
        "Composition builder",
        "Audio mixer",
        "Render",
        "Metadata",
        "License review",
    ]

    print(f"Source: {project}")
    print(f"Destination: {destination}")
    print("Production mode: LOCAL DRAFT")
    print("Stages: " + " -> ".join(stages))

    if args.dry_run:
        print("DRY RUN: No files modified.")
        return 0

    powershell = shutil.which("powershell.exe")
    if not powershell:
        raise RuntimeError("Windows PowerShell not found")

    report = {
        "status": "in_progress",
        "publicationStatus": "BLOCKED_PENDING_REVIEW",
        "stages": [],
        "sourceProject": project.name,
    }

    temporary = tempfile.mkdtemp(
        prefix=".studio-production-",
        dir=project.parent,
    )

    try:
        working = Path(temporary) / "project"

        shutil.copytree(
            project,
            working,
            ignore=shutil.ignore_patterns(
                "renders", "exports", "node_modules",
                "__pycache__", "production_report.json",
            ),
        )

        try:
            reset_generated_sfx(working)

            run_stage(
                "Narration",
                python_command("generate_tts.py", working),
                report,
            )

            if not args.no_bgm:
                run_stage(
                    "Background music",
                    python_command("generate_bgm.py", working),
                    report,
                )

            if not args.no_sfx:
                run_stage(
                    "Sound effects",
                    python_command("generate_sfx.py", working),
                    report,
                )

            configure_audio(
                working, args.no_bgm, args.no_sfx
            )

            validate_project(working, stage="render")

            for name, script in (
                ("Composition builder", "build_subtitles_html.py"),
                ("Audio mixer", "mix_audio.py"),
            ):
                run_stage(
                    name, python_command(script, working), report
                )

            run_stage(
                "Render",
                [
                    powershell,
                    "-NoProfile",
                    "-NonInteractive",
                    "-File",
                    str(SCRIPTS / "render_studio.ps1"),
                    "-ProjectDir",
                    str(working),
                    "-Quality",
                    args.quality,
                    "-OutputName",
                    filename,
                ],
                report,
            )

            run_stage(
                "Metadata",
                python_command("export_metadata.py", working),
                report,
            )

            license_exit = run_stage(
                "License review",
                python_command(
                    "verify_licenses.py",
                    working,
                    "--strict-commercial",
                ),
                report,
                allow_blocked=True,
            )

            report["licenseVerifierExitCode"] = license_exit
            report["compliance"] = assess_compliance(working)
            report["publicationStatus"] = (
                report["compliance"]["publicationStatus"]
            )

            required = [
                f"renders/{filename}",
                "assets/subtitles/full.srt",
                "assets/audio/master_mix.mp3",
                "exports/youtube_metadata.md",
                "exports/youtube_metadata.json",
                "exports/instagram_caption.txt",
                "exports/instagram_metadata.json",
            ]

            for relative in required:
                path = safe_path(
                    working, relative, "Production output", True
                )
                if path.stat().st_size == 0:
                    raise RuntimeError(f"Empty output: {relative}")

            report["status"] = "completed_draft"
            report["outputs"] = required

            write_json(
                working / "production_report.json", report
            )

            if destination.exists():
                raise RuntimeError("Destination appeared during production")

            finalize_project(working, destination)

        except Exception:
            print(
                "Production failed. Original project preserved.",
                file=sys.stderr,
            )
            raise

    finally:
        temporary_path = Path(temporary)
        if destination.exists() and not working.exists():
            shutil.rmtree(temporary_path, ignore_errors=True)
        elif working.exists():
            print(
                f"Recovery workspace preserved: {working}",
                file=sys.stderr,
            )
        else:
            shutil.rmtree(temporary_path, ignore_errors=True)

    print(f"\nDRAFT PRODUCTION COMPLETE: {destination}")
    print("Publication remains blocked pending human review.")
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Produce an isolated documentary draft."
    )
    parser.add_argument("--project", required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--no-bgm", action="store_true")
    parser.add_argument("--no-sfx", action="store_true")
    parser.add_argument(
        "--quality",
        choices=["draft", "looks", "delivery"],
        default="looks",
    )
    parser.add_argument(
        "--output-name",
        default="documentary_720p_looks.mp4",
    )

    try:
        return produce(parser.parse_args())
    except (
        ValueError, OSError, TypeError,
        RuntimeError, subprocess.SubprocessError,
    ) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
