"""Structural research source validation."""

import re

from license_evidence import asset_file, valid_reference


SOURCE_ID = re.compile(r"S[1-9][0-9]{0,5}")

PLACEHOLDER = re.compile(
    r"replace before production|replace this entry|"
    r"example primary source|__PROJECT_TITLE__|"
    r"insert source|todo|placeholder",
    re.IGNORECASE
)


def parse_sources(text):
    records = []
    issues = []
    current = None
    facts_section = False

    for line_number, raw in enumerate(
        text.splitlines(), 1
    ):
        line = raw.strip()

        if line.startswith("## "):
            facts_section = False
            heading = re.fullmatch(
                r"## \[([^\]]+)\]\s+(.+)", line
            )

            if not heading:
                issues.append(
                    f"Malformed source heading at line {line_number}"
                )
                current = None
                continue

            source_id, title = heading.groups()

            current = {
                "id": source_id,
                "title": title.strip(),
                "publisher": "",
                "date": "",
                "urls": [],
                "facts": [],
            }

            records.append(current)
            continue

        if current is None:
            continue

        field = re.fullmatch(
            r"-\s+\*\*([^*]+):\*\*\s*(.*)", line
        )

        if field:
            label, value = field.groups()
            label = label.casefold()
            facts_section = False

            if label in {"publisher", "publisher / author"}:
                if current["publisher"]:
                    issues.append(
                        f"{current['id']}: duplicate publisher"
                    )
                current["publisher"] = value.strip()

            elif label == "date":
                if current["date"]:
                    issues.append(
                        f"{current['id']}: duplicate date"
                    )
                current["date"] = value.strip()

            elif label == "url":
                current["urls"].extend(
                    part.strip()
                    for part in re.split(r"\s+/\s+", value)
                )

            elif label in {
                "verified facts used",
                "facts used",
                "recorded claims"
            }:
                facts_section = True
                if value.strip():
                    current["facts"].append(value.strip())

        elif facts_section and line.startswith("- "):
            current["facts"].append(line[2:].strip())

    return records, issues


def assess_sources(text):
    records, issues = parse_sources(text)
    seen = set()
    valid = []

    if not records:
        issues.append("No research source records")

    for record in records:
        defects = []
        source_id = record["id"]
        key = source_id.casefold()

        if not SOURCE_ID.fullmatch(source_id):
            defects.append("Invalid source ID")

        if key in seen:
            defects.append("Duplicate source ID")

        seen.add(key)

        for field in ("title", "publisher", "date"):
            value = record[field]

            if (
                not value.strip()
                or value.casefold() in {
                    "unknown", "pending", "n/a", "none"
                }
                or PLACEHOLDER.search(value)
            ):
                defects.append(
                    f"Missing or placeholder {field}"
                )

        if not record["urls"]:
            defects.append("Missing source URL")

        for url in record["urls"]:
            if not valid_reference(url):
                defects.append("Invalid or placeholder URL")

        if len(set(record["urls"])) != len(record["urls"]):
            defects.append("Duplicate source URL")

        if not record["facts"] or any(
            not fact.strip() or PLACEHOLDER.search(fact)
            for fact in record["facts"]
        ):
            defects.append("Missing or placeholder research notes")

        if defects:
            issues.extend(
                f"{source_id}: {defect}"
                for defect in defects
            )
        else:
            valid.append(record)

    return {
        "records": records,
        "validRecords": valid,
        "blockers": issues,
        "structuralChecksPassed": not issues,
        "humanReviewRequired": True,
        "researchStatus": "PENDING_HUMAN_REVIEW",
    }


def assess_project_sources(project):
    try:
        path = asset_file(project, "sources.md")

        if path.stat().st_size > 1024 * 1024:
            raise ValueError("Research record exceeds 1 MiB")

        return assess_sources(
            path.read_text(encoding="utf-8-sig")
        )

    except (ValueError, OSError, RuntimeError) as exc:
        return {
            "records": [],
            "validRecords": [],
            "blockers": [f"Invalid research record: {exc}"],
            "structuralChecksPassed": False,
            "humanReviewRequired": True,
            "researchStatus": "PENDING_HUMAN_REVIEW",
        }



def assess_scene_sources(manifest, report):
    """Check scene references without claiming factual accuracy."""

    issues = list(report["blockers"])

    valid_ids = {
        record["id"]
        for record in report["validRecords"]
    }

    counts = {}

    for record in report["records"]:
        key = record["id"].casefold()
        counts[key] = counts.get(key, 0) + 1

    valid_ids = {
        source_id for source_id in valid_ids
        if counts[source_id.casefold()] == 1
    }

    mappings = []

    for scene in manifest["scenes"]:
        scene_id = scene["id"]
        narration = scene.get("narration", "")
        references = scene.get("sourceIds", [])

        defects = []

        if not isinstance(references, list):
            defects.append("sourceIds must be a list")
            references = []

        if narration.strip() and not references:
            defects.append("Narrated scene has no research sources")

        seen = set()
        resolved = []

        for source_id in references:

            if (
                not isinstance(source_id, str)
                or not SOURCE_ID.fullmatch(source_id)
            ):
                defects.append("Invalid source reference")
                continue

            if source_id in seen:
                defects.append(
                    f"Duplicate source reference: {source_id}"
                )
                continue

            seen.add(source_id)

            if source_id not in valid_ids:
                defects.append(
                    f"Unresolved or invalid source: {source_id}"
                )
            else:
                resolved.append(source_id)

        issues.extend(
            f"{scene_id}: {defect}"
            for defect in defects
        )

        mappings.append({
            "sceneId": scene_id,
            "resolvedSourceIds": resolved,
            "blockers": defects,
            "structuralChecksPassed": not defects,
        })

    return {
        **report,
        "blockers": issues,
        "sceneMappings": mappings,
        "structuralChecksPassed": not issues,
        "humanReviewRequired": True,
        "researchStatus": "PENDING_HUMAN_REVIEW",
        "publicationStatus": "BLOCKED_PENDING_REVIEW",
    }


def assess_project_research(project):
    from validate_project import validate_project

    manifest = validate_project(project, stage="draft")

    return assess_scene_sources(
        manifest,
        assess_project_sources(project)
    )


def main():
    import argparse
    import json
    import sys

    parser = argparse.ArgumentParser(
        description="Assess research records and scene mappings."
    )

    parser.add_argument("--project", required=True)
    args = parser.parse_args()

    try:
        report = assess_project_research(args.project)

        print(json.dumps(
            report, indent=2, ensure_ascii=True
        ))

        return 1 if report["blockers"] else 0

    except (ValueError, OSError, RuntimeError, TypeError) as exc:
        print("RESEARCH ASSESSMENT ERROR:", exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
