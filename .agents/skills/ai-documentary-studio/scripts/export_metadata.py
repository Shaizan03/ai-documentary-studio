#!/usr/bin/env python3
"""Generate YouTube title, description, chapter timestamps, SEO tags & compliance report."""

import argparse
import json
import re
import sys
from pathlib import Path
from validate_sources import assess_project_research
from verify_licenses import audit_project


SKILL_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = SKILL_DIR / "config" / "studio.config.json"


def format_chapter_time(seconds: float) -> str:
    total_sec = max(0, int(round(seconds)))
    hours, rem = divmod(total_sec, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def research_citations(report):
    """Export only structurally valid, resolved references."""

    resolved = {
        source_id
        for mapping in report["sceneMappings"]
        for source_id in mapping["resolvedSourceIds"]
    }

    return [
        f"- [{record['id']}] {record['title']}: {url}"
        for record in report["validRecords"]
        if record["id"] in resolved
        for url in record["urls"]
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description="Export YouTube SEO metadata and compliance check.")
    parser.add_argument("--project", required=True, help="Path to documentary project folder")
    args = parser.parse_args()

    project_dir = Path(args.project).resolve()
    manifest_path = project_dir / "project.json"
    if not manifest_path.exists():
        print(f"ERROR: Missing project.json in {project_dir}", file=sys.stderr)
        return 1

    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    yt = manifest.get("youtube", {})
    primary_title = yt.get("primaryTitle") or manifest.get("title", "Documentary")
    alt_titles = yt.get("alternateTitles", [])
    hook = yt.get("hook", "")
    tags = yt.get("tags", [])

    # Enforce YouTube 500-char tag budget cleanly
    fitted_tags = []
    char_count = 0
    for tag in tags:
        add_len = len(tag) + (2 if fitted_tags else 0)
        if char_count + add_len <= 500:
            fitted_tags.append(tag)
            char_count += add_len

    # Chapter timestamps
    chapters = []
    for scene in manifest.get("scenes", []):
        ts = format_chapter_time(float(scene.get("start", 0.0)))
        label = scene.get("title") or scene.get("id")
        chapters.append(f"{ts} {label}")

    research = assess_project_research(project_dir)
    citations = research_citations(research)
    licensing = audit_project(project_dir)
    licensing.pop("project", None)
    attributions = licensing["attributions"]
    blockers = licensing["blockers"]
    edge_warning = config["compliance"]["edgeTtsCommercialWarning"]

    research_notice = (
        "LOCAL DRAFT - Research and rights review required."
    )

    desc_parts = [
        research_notice, "", hook, "", "Chapters:", *chapters
    ]
    if citations:
        desc_parts.extend(["", "Recorded Sources (Human Review Required):", *citations])
    if attributions:
        desc_parts.extend(["", "Music & Asset Attributions:", *attributions])

    description_text = "\n".join(desc_parts).strip()

    md_lines = [
        f"# YouTube Export — {primary_title}",
        "",
        "## Pre-Publish Compliance Check",
        f"- **Voiceover Notice:** {edge_warning}",
    ]
    md_lines.append(
        "- **Publication status:** BLOCKED_PENDING_REVIEW"
    )

    md_lines.append(
        "- **Research status:** PENDING_HUMAN_REVIEW"
    )

    for warning in licensing["warnings"]:
        md_lines.append(f"- **LICENSE WARNING:** {warning}")

    for issue in research["blockers"]:
        md_lines.append(f"- **RESEARCH BLOCKER:** {issue}")

    if blockers:
        for b in blockers:
            md_lines.append(f"- **BLOCKER:** {b}")
    else:
        md_lines.append("- **Asset License Log:** No structural asset blockers detected; human review remains required.")

    md_lines.extend(
        [
            "",
            "## Primary Title",
            primary_title,
            "",
            "## Alternate A/B Titles",
            *([f"- {t}" for t in alt_titles] or ["- (none)"]),
            "",
            "## Description",
            "```text",
            description_text,
            "```",
            "",
            f"## SEO Tags ({char_count}/500 chars)",
            ", ".join(fitted_tags),
        ]
    )

    exports_dir = project_dir / "exports"
    exports_dir.mkdir(parents=True, exist_ok=True)
    md_out = exports_dir / "youtube_metadata.md"
    json_out = exports_dir / "youtube_metadata.json"

    md_out.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    json_out.write_text(
        json.dumps(
            {
                "primaryTitle": primary_title,
                "alternateTitles": alt_titles,
                "description": description_text,
                "chapters": chapters,
                "tags": fitted_tags,
                "tagCharCount": char_count,
                "publicationStatus": "BLOCKED_PENDING_REVIEW",
                "research": research,
                "licensing": licensing,
                "compliance": {
                    "edgeTtsCommercialWarning": edge_warning,
                    "blockers": blockers,
                    "attributionsRequired": attributions,
                },
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )


    ig = manifest.get("instagram", {})
    hashtags = ig.get("hashtags", [
        "#Documentary", "#MiniDocumentary",
        "#Facts", "#Reels"
    ])
    caption = ig.get("caption") or hook or primary_title
    caption = (
        research_notice + "\n\n"
        + caption + "\n\n" + " ".join(hashtags)
    )

    if citations:
        caption += "\n\nRecorded Sources (Human Review Required):\n" + "\n".join(citations)
    if attributions:
        caption += "\n\nCredits:\n" + "\n".join(attributions)

    (exports_dir / "instagram_caption.txt").write_text(
        caption, encoding="utf-8"
    )
    (exports_dir / "instagram_metadata.json").write_text(
        json.dumps({
            "caption": caption,
            "hashtags": hashtags,
            "complianceWarning": edge_warning,
            "publicationStatus": "BLOCKED_PENDING_REVIEW",
            "research": research,
            "licensing": licensing,
            "blockers": blockers
        }, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )
    print("Research status: PENDING_HUMAN_REVIEW")
    print("Publication status: BLOCKED_PENDING_REVIEW")

    for issue in research["blockers"]:
        print("[RESEARCH BLOCKER]", issue)

    print("Exported Instagram Reels metadata.")

    print(f"Exported YouTube metadata to: {md_out}")
    if blockers:
        print("WARNING: License blockers detected — review LICENSE_LOG.md before publishing!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
