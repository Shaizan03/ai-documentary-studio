#!/usr/bin/env python3
"""Evidence-based asset licensing assessment."""

import argparse
import json
import re
import sys

from pathlib import Path

from license_evidence import (
    asset_file,
    asset_sha256,
    evidence_issues,
)

from validate_project import validate_project


SKILL_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = SKILL_DIR / "config/studio.config.json"


def parse_license_table(license_path):
    rows = []

    for line in license_path.read_text(
        encoding="utf-8-sig"
    ).splitlines():

        if not line.strip().startswith("|"):
            continue

        cols = [
            cell.strip()
            for cell in line.strip().strip("|").split("|")
        ]

        first = cols[0].strip("`").strip()

        if first in ("Asset Path", "*(none yet)*"):
            continue

        if re.fullmatch(r"[:\-\s]+", first):
            continue

        if len(cols) not in (6, 13):
            raise ValueError("Malformed license record")

        legacy = len(cols) == 6
        cols += [""] * (13 - len(cols))

        rows.append({
            "asset": first.replace(chr(92), "/"),
            "title": cols[1],
            "source": cols[2],
            "license": cols[3],
            "attributionRequired": cols[4],
            "status": cols[5].strip("`"),
            "creator": cols[6],
            "sourceUrl": cols[7],
            "evidenceReference": cols[8],
            "reviewDate": cols[9],
            "attribution": cols[10],
            "sha256": cols[11],
            "provenance": cols[12],
            "legacy": legacy,
        })

    return rows


def assess_records(project, rows, allowed):
    blockers = []
    attributions = []
    seen = set()

    for record in rows:
        asset = record["asset"]
        key = asset.casefold()
        status = record["status"]
        license_name = record["license"]

        if key in seen:
            blockers.append(
                f"Duplicate license record: {asset}"
            )
            continue

        seen.add(key)

        try:
            asset_file(project, asset)

        except (ValueError, OSError, RuntimeError) as exc:
            blockers.append(
                f"Invalid licensed asset: {asset}: {exc}"
            )
            continue

        if status not in {
            "VERIFIED",
            "ATTRIBUTION_REQUIRED"
        }:
            blockers.append(
                f"Uncleared asset: {asset} ({status})"
            )

        if record.get("legacy"):
            blockers.append(
                f"Legacy record lacks evidence: {asset}"
            )

        if license_name not in allowed:
            blockers.append(
                f"Unsupported commercial license: "
                f"{asset} ({license_name})"
            )

        for issue in evidence_issues(project, record):
            blockers.append(f"{asset}: {issue}")

        if license_name in {"CC-BY 3.0", "CC-BY 4.0"}:

            if not record["attributionRequired"].lower().startswith("yes"):
                blockers.append(
                    f"Attribution requirement missing: {asset}"
                )

            if status != "ATTRIBUTION_REQUIRED":
                blockers.append(
                    f"Incorrect attribution status: {asset}"
                )

            if record.get("attribution"):
                attributions.append(
                    f"- {record['title']} "
                    f"({license_name}): "
                    f"{record['attribution']}"
                )

    return blockers, attributions, seen


def audit_project(project_dir, voice_cleared=False):
    project = Path(project_dir).absolute()

    manifest = validate_project(
        project, stage="draft"
    )

    config = json.loads(
        CONFIG_PATH.read_text(encoding="utf-8-sig")
    )

    allowed = set(
        config["media"]["allowedCommercialLicenses"]
    )

    blockers = []
    warnings = []
    rows = []

    try:
        log = asset_file(project, "LICENSE_LOG.md")
        rows = parse_license_table(log)

    except (ValueError, OSError, RuntimeError) as exc:
        blockers.append(f"Invalid license log: {exc}")

    defects, attributions, logged = assess_records(
        project, rows, allowed
    )

    blockers.extend(defects)

    warnings.append(
        config["compliance"]["edgeTtsCommercialWarning"]
    )

    if voice_cleared:
        blockers.append(
            "Voice clearance flag is not rights evidence."
        )

    generated_audio = {
        "assets/audio/master_mix.mp3",
        "assets/audio/_voice_track.wav",
    }

    referenced = set()

    for scene in manifest.get("scenes", []):
        voice = scene.get("audioPath")

        if voice:
            generated_audio.add(
                voice.replace(chr(92), "/").casefold()
            )

        media = scene.get("variables", {}).get("mediaPath")

        if media:
            referenced.add(
                media.replace(chr(92), "/")
            )

    audio = manifest.get("audio", {})

    for field in ("bgmPath", "transitionSfxPath"):
        if audio.get(field):
            referenced.add(
                audio[field].replace(chr(92), "/")
            )

    for item in audio.get("sfx", []):
        referenced.add(
            item["path"].replace(chr(92), "/")
        )

    for relative in sorted(referenced):

        try:
            asset_file(project, relative)

        except (ValueError, OSError, RuntimeError) as exc:
            blockers.append(
                f"Invalid referenced asset: {relative}: {exc}"
            )

        if relative.casefold() not in logged:
            blockers.append(
                f"Unlogged referenced asset: {relative}"
            )

    for folder in ("assets/media", "assets/audio"):
        directory = project / folder

        if not directory.exists():
            continue

        for path in directory.rglob("*"):

            if path.is_symlink() or (
                getattr(
                    path.lstat(),
                    "st_file_attributes", 0
                ) & 1024
            ):
                blockers.append(
                    f"Unsafe asset entry: {path.name}"
                )
                continue

            if not path.is_file():
                continue

            relative = path.relative_to(
                project
            ).as_posix()

            key = relative.casefold()

            if key in generated_audio:
                continue

            if key not in logged:
                blockers.append(
                    f"Unlogged asset: {relative}"
                )

    return {
        "project": str(project),
        "loggedAssets": len(rows),
        "attributions": attributions,
        "warnings": warnings,
        "blockers": list(dict.fromkeys(blockers)),
        "commercialReady": (
            not blockers and not warnings
        ),
        "humanReviewRequired": True,
        "publicationStatus": "BLOCKED_PENDING_REVIEW",
    }


def main():
    parser = argparse.ArgumentParser(
        description="Assess asset rights evidence."
    )

    parser.add_argument("--project", required=True)

    parser.add_argument(
        "--voice-cleared",
        action="store_true",
        help="Deprecated; cannot grant clearance."
    )

    parser.add_argument(
        "--strict-commercial",
        action="store_true"
    )

    args = parser.parse_args()

    report = audit_project(
        Path(args.project),
        voice_cleared=args.voice_cleared
    )

    print("=== Evidence-based License Assessment ===")
    print("Logged assets:", report["loggedAssets"])

    for warning in report["warnings"]:
        print("[WARNING]", warning)

    for blocker in report["blockers"]:
        print("[BLOCKER]", blocker)

    print(
        "Publication status:",
        report["publicationStatus"]
    )

    if report["blockers"]:
        return 1

    if (
        args.strict_commercial
        and not report["commercialReady"]
    ):
        return 1

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())

    except (ValueError, OSError, RuntimeError) as exc:
        print("ASSESSMENT ERROR:", exc, file=sys.stderr)
        raise SystemExit(2)
