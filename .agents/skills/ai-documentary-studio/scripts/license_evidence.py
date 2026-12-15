"""Asset evidence and integrity validation."""

import hashlib
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from validate_project import safe_path


def asset_file(project, relative):
    project = Path(project).absolute()

    if not isinstance(relative, str):
        raise ValueError("Invalid asset path")

    path = safe_path(
        project, relative, "Licensed asset", True
    )

    original = project / relative

    for item in (original, *original.parents):
        if item.is_symlink():
            raise ValueError("Symbolic link rejected")

        if item.exists():
            attrs = getattr(
                item.lstat(), "st_file_attributes", 0
            )
            if attrs & 1024:
                raise ValueError("Reparse point rejected")

        if item == project:
            break

    if not path.is_file():
        raise ValueError("Invalid asset file")

    return path


def sha256_file(path):
    digest = hashlib.sha256()

    with Path(path).open("rb") as source:
        for chunk in iter(
            lambda: source.read(65536), b""
        ):
            digest.update(chunk)

    return digest.hexdigest()


def asset_sha256(project, relative):
    return sha256_file(
        asset_file(project, relative)
    )


def valid_reference(value):
    if not isinstance(value, str):
        return False

    if any(
        c.isspace() or ord(c) < 32 or ord(c) == 127
        for c in value
    ):
        return False

    if chr(92) in value:
        return False

    try:
        parsed = urlsplit(value)
        host = parsed.hostname or ""

        return (
            parsed.scheme == "https"
            and bool(host)
            and "." in host
            and parsed.username is None
            and parsed.password is None
            and parsed.port in (None, 443)
            and host not in {
                "example.com", "example.org",
                "example.net", "localhost"
            }
            and not host.endswith((
                ".example.com", ".example.org",
                ".example.net", ".local", ".invalid"
            ))
        )

    except ValueError:
        return False


def evidence_issues(project, record):
    issues = []

    for field in (
        "asset", "creator", "sourceUrl",
        "license", "evidenceReference",
        "reviewDate", "attribution", "sha256"
    ):
        value = record.get(field)

        if (
            not isinstance(value, str)
            or not value.strip()
            or value.strip().casefold() in {
                "unknown", "pending", "n/a", "none",
                "unknown creator", "-", "placeholder"
            }
        ):
            issues.append(
                f"Missing or incomplete field: {field}"
            )

    for field in ("sourceUrl", "evidenceReference"):
        if not valid_reference(record.get(field)):
            issues.append(
                f"Invalid HTTPS reference: {field}"
            )

    try:
        raw_date = record.get("reviewDate", "")
        reviewed = date.fromisoformat(raw_date)

        if (
            reviewed.isoformat() != raw_date
            or reviewed > date.today()
        ):
            raise ValueError("Invalid date")

    except (ValueError, TypeError):
        issues.append("Invalid review date")

    expected = record.get("sha256", "")

    if (
        not isinstance(expected, str)
        or not re.fullmatch(r"[a-f0-9]{64}", expected)
    ):
        issues.append("Invalid SHA-256 digest")

    else:
        try:
            actual = asset_sha256(
                project, record.get("asset")
            )

            if actual != expected:
                issues.append("Asset SHA-256 mismatch")

        except (ValueError, OSError, RuntimeError) as exc:
            issues.append(f"Invalid asset: {exc}")

    return issues


import os
import tempfile


LICENSE_COLUMNS = (
    "Asset Path", "Title", "Source / Creator",
    "License", "Attribution Required", "Status",
    "Creator", "Source URL", "Evidence Reference",
    "Review Date", "Attribution", "SHA-256",
    "Provenance"
)


def clean_cell(value):
    return (
        str(value or "")
        .replace("|", "&#124;")
        .replace("`", "&#96;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\r", " ")
        .replace("\n", " ")
        .strip()
    )


def register_asset(
    project, relative, title, creator,
    source_url, license_name, attribution_required,
    status="PENDING_REVIEW", provenance="external"
):
    project = Path(project).absolute()

    asset_file(project, relative)

    relative = relative.replace(chr(92), "/")

    log = asset_file(project, "LICENSE_LOG.md")

    if status not in {
        "PENDING_REVIEW",
        "UNVERIFIED_BLOCKER",
        "WARNING_SHARE_ALIKE"
    }:
        raise ValueError(
            "Registration cannot grant rights clearance"
        )

    original = log.read_text(encoding="utf-8-sig")
    lines = original.splitlines()

    rows = []
    retained = []

    for line in lines:
        if not line.strip().startswith("|"):
            retained.append(line)
            continue

        cols = [
            cell.strip()
            for cell in line.strip().strip("|").split("|")
        ]

        first = cols[0].strip("`").strip()

        if first == "Asset Path":
            continue

        if re.fullmatch(r"[:\-\s]+", first):
            continue

        if first == "*(none yet)*":
            continue

        if len(cols) not in (6, 13):
            raise ValueError("Malformed license record")

        key = first.replace(chr(92), "/").casefold()

        if key == relative.casefold():
            continue

        rows.append(
            cols + [""] * (13 - len(cols))
        )

    row = [
        relative,
        title,
        f"{creator} ({source_url})",
        license_name,
        attribution_required,
        status,
        creator,
        source_url,
        "",
        "",
        "",
        asset_sha256(project, relative),
        provenance
    ]

    rows.append([clean_cell(value) for value in row])

    header = "| " + " | ".join(LICENSE_COLUMNS) + " |"
    separator = "| " + " | ".join(
        ["---"] * len(LICENSE_COLUMNS)
    ) + " |"

    table = [header, separator]

    for record in rows:
        table.append(
            "| " + " | ".join(record) + " |"
        )

    updated = (
        "\n".join(retained).rstrip()
        + "\n\n"
        + "\n".join(table)
        + "\n"
    )

    temporary = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=log.parent,
            prefix=".license-",
            suffix=".tmp",
            delete=False
        ) as output:
            temporary = Path(output.name)
            output.write(updated)

        os.replace(temporary, log)

    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
