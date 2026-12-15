#!/usr/bin/env python3
"""Scaffold a new AI Documentary Studio project with style presets and 720p@24fps defaults."""

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

from validate_project import validate_project, ValidationError


SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATE_DIR = SKILL_DIR / "resources" / "template"
CONFIG_PATH = SKILL_DIR / "config" / "studio.config.json"
STYLES_PATH = SKILL_DIR / "config" / "styles.json"


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", value.strip().lower()).strip("-")
    return slug or "documentary-project"


def replace_tokens(file_path: Path, replacements: dict[str, str]) -> None:
    text = file_path.read_text(encoding="utf-8")
    if file_path.suffix.lower() == ".json":
        def substitute(value):
            if isinstance(value, str):
                pattern = "|".join(re.escape(k) for k in replacements)
                return re.sub(
                    pattern,
                    lambda match: replacements[match.group(0)],
                    value
                )
            if isinstance(value, list):
                return [substitute(item) for item in value]
            if isinstance(value, dict):
                return {k: substitute(v) for k, v in value.items()}
            return value

        data = substitute(json.loads(text))
        text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    else:
        for key, val in replacements.items():
            text = text.replace(key, val)
    file_path.write_text(text, encoding="utf-8")


def build_theme_css(theme: dict) -> str:
    return (
        "      :root {\n"
        f"        --bg-primary: {theme['bgPrimary']};\n"
        f"        --bg-secondary: {theme['bgSecondary']};\n"
        f"        --accent: {theme['accent']};\n"
        f"        --accent-2: {theme['accent2']};\n"
        f"        --ink: {theme['ink']};\n"
        f"        --muted: {theme['muted']};\n"
        f"        --card-bg: {theme['cardBg']};\n"
        f"        --border-accent: {theme['borderAccent']};\n"
        f"        --font-heading: {theme['fontHeading']};\n"
        f"        --font-body: {theme['fontBody']};\n"
        "      }"
    )


def apply_theme_to_html(html_path: Path, theme_css: str) -> None:
    text = html_path.read_text(encoding="utf-8")
    pattern = re.compile(r"(/\* THEME_VARS_START \*/)(.*?)(/\* THEME_VARS_END \*/)", re.DOTALL)
    if pattern.search(text):
        text = pattern.sub(rf"\1\n{theme_css}\n      \3", text, count=1)
        html_path.write_text(text, encoding="utf-8")


def main() -> int:
    styles = json.loads(STYLES_PATH.read_text(encoding="utf-8"))
    style_choices = list(styles.keys())

    parser = argparse.ArgumentParser(description="Initialize a new AI Documentary Studio project.")
    parser.add_argument("--name", required=True, help="Target project directory path/name")
    parser.add_argument("--title", default=None, help="Documentary title")
    parser.add_argument(
        "--language",
        choices=["en", "hi", "hinglish"],
        default="en",
        help="Primary narration language preset",
    )
    parser.add_argument(
        "--style",
        choices=style_choices,
        default="cinematic",
        help="Documentary visual/audio style preset",
    )
    parser.add_argument("--voice", default=None, help="Optional Edge-TTS voice override")
    parser.add_argument("--format", choices=["vertical", "landscape"], default="vertical")
    args = parser.parse_args()
    template_dir = TEMPLATE_DIR.parent / "template-vertical" if args.format == "vertical" else TEMPLATE_DIR

    target_dir = Path(args.name).resolve()
    if target_dir.name.lower() == "documentary-demo":
        print("ERROR: Refusing to overwrite preserved 'documentary-demo' project.", file=sys.stderr)
        return 1

    if target_dir.exists() and any(target_dir.iterdir()):
        print(f"ERROR: Target directory already exists and is not empty: {target_dir}", file=sys.stderr)
        return 1

    if not template_dir.exists():
        print(f"ERROR: Template directory missing: {TEMPLATE_DIR}", file=sys.stderr)
        return 1

    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    lang_cfg = config["voices"][args.language]
    voice = args.voice or lang_cfg["male_documentary"]
    rate = lang_cfg.get("defaultRate", "+0%")
    pitch = lang_cfg.get("defaultPitch", "+0Hz")
    project_id = slugify(target_dir.name)
    title = args.title or target_dir.name.replace("-", " ").title()

    shutil.copytree(template_dir, target_dir, dirs_exist_ok=True)
    for subdir in ["assets/audio", "assets/audio/sfx", "assets/subtitles", "assets/media", "renders", "exports"]:
        (target_dir / subdir).mkdir(parents=True, exist_ok=True)

    replacements = {
        "__PROJECT_ID__": project_id,
        "__PROJECT_TITLE__": title,
        "__LANGUAGE__": args.language,
        "__STYLE__": args.style,
        "__VOICE__": voice,
        "__RATE__": rate,
        "__PITCH__": pitch,
    }

    for rel in ["package.json", "project.json", "sources.md", "LICENSE_LOG.md"]:
        fp = target_dir / rel
        if fp.exists():
            replace_tokens(fp, replacements)

    theme_css = build_theme_css(styles[args.style]["theme"])
    for html_file in [target_dir / "index.html", *(target_dir / "compositions").glob("*.html")]:
        apply_theme_to_html(html_file, theme_css)

    try:
        validate_project(target_dir, stage="draft")
    except (ValueError, OSError, TypeError, RuntimeError) as exc:
        print(f"ERROR: Project validation failed: {exc}", file=sys.stderr)
        return 1

    print("Project manifest validation passed.")
    print(f"Initialized AI Documentary Studio project at: {target_dir}")
    print(f"  Style    : {args.style} ({styles[args.style]['label']})")
    print(f"  Language : {args.language}")
    print(f"  Voice    : {voice} (rate={rate}, pitch={pitch})")
    dimensions = "720x1280" if args.format == "vertical" else "1280x720"
    print(f"  Profile  : {dimensions} @ 24 FPS, looks quality, 1 worker, low-memory mode (35s limit)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
