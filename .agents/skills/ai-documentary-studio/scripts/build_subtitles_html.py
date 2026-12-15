#!/usr/bin/env python3
"""Inject deterministic scene slots, style theme tokens, transitions, and subtitle cues into HTML."""

import argparse
import html
import json
import re
import sys
from pathlib import Path

from validate_project import validate_project, safe_path, number


SKILL_DIR = Path(__file__).resolve().parent.parent
STYLES_PATH = SKILL_DIR / "config" / "styles.json"


def replace_block(content: str, start_marker: str, end_marker: str, replacement: str) -> str:
    pattern = re.compile(
        rf"({re.escape(start_marker)})(.*?)({re.escape(end_marker)})",
        re.DOTALL,
    )
    if not pattern.search(content):
        raise ValueError(f"Markers not found: {start_marker} ... {end_marker}")
    return pattern.sub(
        lambda m: m.group(1) + "\n" + replacement + "\n      " + m.group(3),
        content,
        count=1,
    )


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



def build_style_css(style_name):
    designs = {
        "cinematic": """
          .headline, .title {
            text-shadow: 0 3px 12px rgba(0,0,0,.65);
          }
          .scrim-panel {
            border-left: 5px solid var(--accent);
          }
          .bar { border-radius: 5px; }
        """,
        "historical": """
          .headline, .title {
            font-family: var(--font-heading);
            font-weight: 600;
          }
          .scrim-panel, .event {
            border: 2px solid var(--border-accent);
            border-radius: 2px;
          }
          .bar { border-radius: 0; }
          .kicker { letter-spacing: .12em; }
        """,
        "investigative": """
          .scrim-panel, .event {
            border-left: 6px solid var(--accent);
            border-radius: 0;
          }
          .kicker {
            text-decoration: underline;
            text-underline-offset: 5px;
          }
          .bar { border-radius: 0; }
          .credit-pill { border-radius: 0; }
        """,
        "educational": """
          .scrim-panel, .event {
            border-radius: 18px;
            border: 2px solid var(--border-accent);
          }
          .bar { border-radius: 12px; }
          .track { border-radius: 12px; }
          .headline, .title { font-weight: 700; }
        """,
        "modern_infographic": """
          .scrim-panel, .event {
            border-radius: 4px;
            border-top: 4px solid var(--accent-2);
          }
          .bar {
            border-radius: 0;
            background-image: repeating-linear-gradient(
              90deg, transparent 0px, transparent 18px,
              rgba(0,0,0,.15) 18px,
              rgba(0,0,0,.15) 20px
            );
          }
          .kicker { letter-spacing: .08em; }
          .value { font-weight: 800; }
        """
    }

    if style_name not in designs:
        raise ValueError("Unknown visual style")

    return designs[style_name]


def build_transition_js(scenes, style_cfg, vertical=False):
    motion = style_cfg.get("motion", {})
    transition = motion.get("transitionStyle", "cross-zoom")

    presets = {
        "cross-zoom": (
            "{opacity:0.8,scale:1.01}",
            "power2.out", 0.55
        ),
        "archival-dissolve": (
            "{opacity:0.15}",
            "sine.inOut", 0.8
        ),
        "dossier-slide": (
            "{opacity:0.7,x:-12}",
            "power3.out", 0.3
        ),
        "clean-slide": (
            "{opacity:0.65,y:12}",
            "power2.out", 0.45
        ),
        "grid-snap": (
            "{opacity:0.75,y:-8}",
            "power1.out", 0.2
        )
    }

    initial, ease, length = presets.get(
        transition, presets["cross-zoom"]
    )

    if vertical and transition == "cross-zoom":
        initial = "{opacity:0.8}"

    lines = []

    for scene in scenes:
        sid = scene["id"]
        start = float(scene["start"])
        duration = min(length, float(scene["duration"]) * 0.2)

        lines.append(
            f'tl.fromTo("#{sid}", {initial}, '
            f'{{opacity:1,x:0,y:0,scale:1,'
            f'duration:{duration:.4f},ease:"{ease}"}},'
            f'{start});'
        )

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Inject deterministic subtitles, style theme & scene timing.")
    parser.add_argument("--project", required=True, help="Path to documentary project folder")
    args = parser.parse_args()

    project_dir = Path(args.project).resolve()
    manifest_path = project_dir / "project.json"
    index_path = project_dir / "index.html"
    cues_path = project_dir / "assets" / "subtitles" / "cues.json"

    if not manifest_path.exists() or not index_path.exists():
        print("ERROR: Missing project.json or index.html.", file=sys.stderr)
        return 1

    styles = json.loads(STYLES_PATH.read_text(encoding="utf-8"))
    manifest = validate_project(project_dir, stage="draft")
    index_path = safe_path(project_dir, "index.html", "Index", True)
    cues_path = safe_path(
        project_dir, "assets/subtitles/cues.json", "Subtitle cues"
    )
    style_name = manifest.get("style", "cinematic")
    if style_name not in styles:
        print(f"WARNING: Unknown style '{style_name}', falling back to 'cinematic'.")
        style_name = "cinematic"
    style_cfg = styles[style_name]
    theme_css = build_theme_css(style_cfg["theme"])
    theme_css += "\n" + build_style_css(style_name)

    scenes = manifest.get("scenes", [])
    total_dur = round(
        scenes[-1]["start"] + scenes[-1]["duration"], 3
    )

    cues = []
    if cues_path.exists():
        cues = json.loads(cues_path.read_text(encoding="utf-8"))

    if not isinstance(cues, list):
        raise ValueError("Subtitle cues must be a list")

    previous_end = 0.0

    for i, cue in enumerate(cues):
        label = f"Subtitle cue {i}"

        if not isinstance(cue, dict):
            raise ValueError(f"{label}: invalid object")

        if not isinstance(cue.get("text"), str):
            raise ValueError(f"{label}: invalid text")

        start = number(cue.get("start"), label + " start")
        duration = number(
            cue.get("duration"), label + " duration", 0.001
        )
        end = number(cue.get("end", start + duration), label + " end")

        if abs(end - start - duration) > 0.002:
            raise ValueError(f"{label}: inconsistent duration")

        if start < previous_end - 0.002:
            raise ValueError(f"{label}: overlapping or unordered cue")

        if end > total_dur + 0.002:
            raise ValueError(f"{label}: exceeds project duration")

        previous_end = end

    # Resolve reusable compositions with scene-specific timing.
    composition_groups = {}
    scene_sources = {}
    generated_paths = set()

    for scene in scenes:
        source = safe_path(
            project_dir, scene["composition"], "Composition", True
        )
        composition_groups.setdefault(source, []).append(scene)

    for source, group in composition_groups.items():
        conflicting = any(
            abs(scene["duration"] - group[0]["duration"]) > 0.001
            for scene in group
        )

        for scene in group:
            destination = source

            if conflicting:
                filename = (
                    f"_generated_{source.stem}_{scene['id']}.html"
                )
                relative = source.parent.relative_to(project_dir) / filename
                destination = safe_path(
                    project_dir, relative.as_posix(),
                    "Generated composition"
                )

                if destination in composition_groups:
                    raise ValueError("Generated composition collision")

                if destination in generated_paths:
                    raise ValueError("Duplicate generated composition")

                if destination.exists():
                    existing = destination.read_text(encoding="utf-8")
                    if not existing.startswith(
                        "<!-- STUDIO_GENERATED_COMPOSITION -->"
                    ):
                        raise ValueError("Refusing to overwrite existing file")

                generated_paths.add(destination)

            scene_sources[scene["id"]] = (source, destination)

    scene_lines = []
    for scene in scenes:
        sid = html.escape(scene["id"], quote=True)
        comp = html.escape(
            scene_sources[scene["id"]][1]
            .relative_to(project_dir).as_posix(),
            quote=True
        )
        start = scene.get("start", 0)
        dur = scene.get("duration", 10)
        vars_attr = ""
        if scene.get("variables"):
            vars_json = html.escape(json.dumps(scene["variables"], ensure_ascii=False), quote=True)
            vars_attr = f'\n        data-variable-values="{vars_json}"'
        scene_lines.append(
            f'      <div\n'
            f'        id="{sid}"\n'
            f'        class="clip scene-slot"\n'
            f'        data-composition-id="{sid}"\n'
            f'        data-composition-src="{comp}"\n'
            f'        data-start="{start}"\n'
            f'        data-duration="{dur}"{vars_attr}\n'
            f'      ></div>'
        )

    sub_lines = []
    for i, cue in enumerate(cues):
        text = html.escape(cue["text"])
        start = cue["start"]
        dur = cue["duration"]
        sub_lines.append(
            f'        <div id="sub-{i:04d}" class="clip subtitle-cue" '
            f'data-start="{start}" data-duration="{dur}">{text}</div>'
        )

    html_text = index_path.read_text(encoding="utf-8")
    html_text = re.sub(
        r'(<div\s+id="root"[^>]*data-duration=")[^"]*(")',
        rf"\g<1>{total_dur}\g<2>",
        html_text,
        count=1,
    )
    html_text = replace_block(html_text, "<!-- SCENES_START -->", "<!-- SCENES_END -->", "\n".join(scene_lines))
    html_text = replace_block(
        html_text,
        "<!-- SUBTITLES_START -->",
        "<!-- SUBTITLES_END -->",
        "\n".join(sub_lines) if sub_lines else "<!-- no subtitle cues -->",
    )
    if "/* THEME_VARS_START */" in html_text:
        html_text = replace_block(html_text, "/* THEME_VARS_START */", "/* THEME_VARS_END */", theme_css)
    if "/* TRANSITIONS_START */" in html_text:
        html_text = replace_block(
            html_text,
            "/* TRANSITIONS_START */",
            "/* TRANSITIONS_END */",
            build_transition_js(scenes, style_cfg, vertical=manifest.get("video", {}).get("aspectRatio") == "9:16"),
        )
    # Prepare every composition before publishing HTML.
    updates = {}
    durations = {}

    for scene in scenes:
        source_path, comp_path = scene_sources[scene["id"]]
        dur = scene["duration"]

        if source_path == index_path or comp_path == index_path:
            raise ValueError("Index cannot be a mounted composition")

        if comp_path in durations:
            if abs(durations[comp_path] - dur) > 0.001:
                raise ValueError(
                    f"Conflicting durations for {comp_path.name}"
                )
            continue

        durations[comp_path] = dur
        comp_html = source_path.read_text(encoding="utf-8")

        if comp_path != source_path:
            comp_html = (
                "<!-- STUDIO_GENERATED_COMPOSITION -->\n" + comp_html
            )

        comp_html = re.sub(
            r'(data-start="0"\s+data-duration=")[^"]*(")',
            lambda m: m.group(1) + str(dur) + m.group(2),
            comp_html,
        )

        if "/* THEME_VARS_START */" in comp_html:
            comp_html = replace_block(
                comp_html,
                "/* THEME_VARS_START */",
                "/* THEME_VARS_END */",
                theme_css,
            )

        updates[comp_path] = comp_html

    for comp_path, comp_html in updates.items():
        comp_path.write_text(comp_html, encoding="utf-8")

    index_path.write_text(html_text, encoding="utf-8")

    print(
        f"Updated {index_path.name} (style={style_name}): {len(scenes)} scene(s), "
        f"{len(cues)} subtitle cue(s), duration={total_dur}s."
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, TypeError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
