"""Shared project validation for AI Documentary Studio."""

import argparse
import json
import math
import re
import sys
from pathlib import Path, PureWindowsPath

MAX_DURATION = 35.0
TOLERANCE = 0.001

LANGUAGES = {"en", "hi", "hinglish"}
STYLES = {
    "cinematic", "historical", "investigative",
    "educational", "modern_infographic"
}

PROFILES = {
    (720, 1280): "9:16",
    (1280, 720): "16:9",
}


class ValidationError(ValueError):
    """Invalid project input."""


def require(condition, message):
    if not condition:
        raise ValidationError(message)


def number(value, label, minimum=0):
    require(
        type(value) in (int, float)
        and math.isfinite(value)
        and value >= minimum,
        f"{label}: invalid numeric value"
    )
    return value


def safe_id(value, label):
    require(
        isinstance(value, str)
        and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", value)
        and not PureWindowsPath(value).is_reserved(),
        f"{label}: invalid identifier"
    )
    return value


def safe_path(root, value, label, must_exist=False):
    require(
        isinstance(value, str) and bool(value.strip()),
        f"{label}: path required"
    )

    win = PureWindowsPath(value)
    require(
        not win.drive and not win.root
        and not Path(value).is_absolute()
        and ".." not in win.parts,
        f"{label}: unsafe path"
    )

    for part in win.parts:
        require(
            not re.search(r'[<>:"|?*\x00-\x1f]', part)
            and not part.endswith((" ", "."))
            and not PureWindowsPath(part).is_reserved(),
            f"{label}: unsafe path component"
        )

    root = Path(root).resolve()
    target = root.joinpath(*win.parts).resolve()

    require(
        target != root and target.is_relative_to(root),
        f"{label}: path escapes project"
    )

    if must_exist:
        require(target.is_file(), f"{label}: file missing")

    return target



def validate_chart_data(variables):
    import math

    if not any(k in variables for k in ("labelsJson", "valuesJson")):
        return

    def parse(key):
        raw = variables.get(key)
        require(
            isinstance(raw, str) and len(raw) <= 4096,
            f"Invalid chart {key}"
        )
        try:
            return json.loads(raw)
        except ValueError as exc:
            raise ValueError(f"Invalid chart JSON: {key}") from exc

    labels = parse("labelsJson")
    values = parse("valuesJson")

    require(
        isinstance(labels, list) and isinstance(values, list),
        "Chart data must contain arrays"
    )
    require(
        1 <= len(labels) <= 5 and len(labels) == len(values),
        "Chart requires 1-5 matching labels and values"
    )
    require(
        all(isinstance(x, str) and x.strip()
            and len(x.encode("utf-16-le")) // 2 <= 30
            for x in labels),
        "Invalid chart labels"
    )
    require(
        all(type(x) in (int, float)
            and 0 <= x <= 1e12 and math.isfinite(x)
            for x in values),
        "Invalid chart values"
    )

    unit = variables.get("unit", "")
    require(
        isinstance(unit, str)
        and len(unit.encode("utf-16-le")) // 2 <= 12,
        "Invalid chart unit"
    )



def parse_visual_records(variables, key, minimum, maximum):
    raw = variables.get(key)

    require(
        isinstance(raw, str) and len(raw) <= 8192,
        f"Invalid {key}"
    )

    try:
        records = json.loads(raw)
    except ValueError as exc:
        raise ValueError(f"Invalid JSON: {key}") from exc

    require(
        isinstance(records, list)
        and minimum <= len(records) <= maximum,
        f"Invalid record count: {key}"
    )

    require(
        all(isinstance(record, dict) for record in records),
        f"Invalid records: {key}"
    )

    return records


def visual_text(value, maximum):
    return (
        isinstance(value, str)
        and bool(value.strip())
        and len(value.encode("utf-16-le")) // 2 <= maximum
    )


def validate_map_data(variables):
    import math

    if "pointsJson" not in variables:
        return

    points = parse_visual_records(
        variables, "pointsJson", 1, 5
    )

    for point in points:
        require(
            visual_text(point.get("label"), 30),
            "Invalid map point label"
        )

        for key, limit in (("lat", 90), ("lon", 180)):
            value = point.get(key)

            require(
                type(value) in (int, float)
                and -limit <= value <= limit
                and math.isfinite(value),
                f"Invalid map coordinate: {key}"
            )

    coordinates = [
        (point["lat"], point["lon"]) for point in points
    ]

    require(
        len(set(coordinates)) == len(coordinates),
        "Duplicate map coordinates"
    )


def validate_timeline_data(variables):
    if "eventsJson" not in variables:
        return

    events = parse_visual_records(
        variables, "eventsJson", 1, 4
    )

    for event in events:
        require(
            visual_text(event.get("date"), 24),
            "Invalid timeline date label"
        )
        require(
            visual_text(event.get("label"), 80),
            "Invalid timeline event label"
        )



def validate_media_options(variables):
    import math

    require(
        variables.get("mediaType", "photo") in ("photo", "video"),
        "Invalid media type"
    )

    require(
        variables.get("mediaFit", "contain") in ("contain", "cover"),
        "Invalid media framing"
    )

    offset = variables.get("mediaStart", 0)

    require(
        type(offset) in (int, float)
        and 0 <= offset <= 10
        and math.isfinite(offset),
        "Invalid media trim offset"
    )

    scale = variables.get("kenBurnsScale", 1.08)

    require(
        type(scale) in (int, float)
        and 1 <= scale <= 1.15
        and math.isfinite(scale),
        "Invalid photo zoom scale"
    )

    if variables.get("mediaType", "photo") == "photo":
        require(offset == 0, "Photo cannot have a trim offset")


def validate_footage_interval(available, offset, duration):
    import math

    require(
        all(type(x) in (int, float) and math.isfinite(x)
            for x in (available, offset, duration)),
        "Invalid footage timing"
    )

    require(
        available > 0 and offset >= 0 and duration > 0,
        "Invalid footage interval"
    )

    require(
        offset + duration <= available + 0.001,
        "Video footage is shorter than the requested playback interval"
    )


def validate_footage_file(path, offset, duration):
    import subprocess

    try:
        result = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-select_streams", "v:0",
                "-show_entries", "stream=duration",
                "-of", "json",
                str(path)
            ],
            capture_output=True,
            text=True,
            timeout=30,
            check=True
        )

        streams = json.loads(result.stdout).get("streams", [])

        require(
            len(streams) == 1,
            "Video stream missing"
        )

        available = float(streams[0]["duration"])

    except (OSError, subprocess.SubprocessError,
            KeyError, TypeError, ValueError) as exc:
        raise ValueError(
            f"Unable to verify footage duration: {path.name}"
        ) from exc

    validate_footage_interval(available, offset, duration)


def validate_project(root, stage="draft"):
    root = Path(root).resolve()
    require(stage in {"draft", "render"}, "Invalid stage")

    manifest = safe_path(
        root, "project.json", "manifest", True
    )

    with manifest.open(encoding="utf-8-sig") as handle:
        data = json.load(handle)

    require(isinstance(data, dict), "Manifest must be an object")
    safe_id(data.get("id"), "project.id")

    require(
        isinstance(data.get("title"), str)
        and bool(data["title"].strip()),
        "Project title required"
    )
    require(
        data.get("language") in LANGUAGES,
        "Unsupported language"
    )
    require(
        data.get("style", "cinematic") in STYLES,
        "Unsupported style"
    )

    video = data.get("video")
    require(isinstance(video, dict), "Video settings required")

    width = video.get("width")
    height = video.get("height")

    require(
        type(width) is int and type(height) is int,
        "Video dimensions must be integers"
    )

    profile = PROFILES.get((width, height))
    require(profile is not None, "Unsupported video profile")
    require(video.get("fps") == 24, "FPS must be 24")
    require(
        video.get("aspectRatio", profile) == profile,
        "Aspect ratio conflicts with dimensions"
    )

    limit = number(
        video.get("maxDurationSeconds", MAX_DURATION),
        "Maximum duration", 0.001
    )
    require(limit <= MAX_DURATION, "Duration limit exceeds 35s")

    scenes = data.get("scenes")
    require(
        isinstance(scenes, list) and bool(scenes),
        "At least one scene required"
    )

    seen = set()
    end = 0.0

    for index, scene in enumerate(scenes):
        label = f"scenes[{index}]"
        require(isinstance(scene, dict), f"{label}: invalid scene")

        scene_id = safe_id(scene.get("id"), label)
        require(
            scene_id.casefold() not in seen,
            f"{label}: duplicate scene ID"
        )
        seen.add(scene_id.casefold())

        start = number(scene.get("start"), f"{label}.start")
        duration = number(
            scene.get("duration"), f"{label}.duration", 0.001
        )

        require(
            abs(start - end) <= TOLERANCE,
            f"{label}: scene gap or overlap"
        )

        end = start + duration
        require(end <= limit + TOLERANCE, "Duration limit exceeded")

        composition = safe_path(
            root, scene.get("composition"),
            f"{label}.composition", True
        )
        require(
            composition.suffix.lower() == ".html",
            f"{label}: composition must be HTML"
        )

        narration = scene.get("narration", "")
        require(
            isinstance(narration, str),
            f"{label}: narration must be text"
        )

        audio_path = scene.get("audioPath")
        if audio_path:
            safe_path(
                root, audio_path, f"{label}.audioPath",
                stage == "render"
            )

        if stage == "render" and narration.strip():
            require(audio_path, f"{label}: narration audio missing")

        if "audioDuration" in scene:
            audio_duration = number(
                scene["audioDuration"], f"{label}.audioDuration"
            )
            if stage == "render":
                require(
                    audio_duration <= duration + TOLERANCE,
                    f"{label}: narration exceeds scene duration"
                )

        variables = scene.get("variables", {})
        require(
            isinstance(variables, dict),
            f"{label}: invalid variables"
        )

        if Path(scene["composition"]).name == "scene-chart.html":
            validate_chart_data(variables)

        if Path(scene["composition"]).name == "scene-map.html":
            validate_map_data(variables)

        if Path(scene["composition"]).name == "scene-timeline.html":
            validate_timeline_data(variables)

        if Path(scene["composition"]).name == "scene-media.html":
            validate_media_options(variables)

            if (stage == "render"
                    and variables.get("mediaType") == "video"
                    and variables.get("mediaPath")):
                footage = safe_path(
                    Path(root).resolve(),
                    variables["mediaPath"],
                    "Video footage",
                    True
                )
                validate_footage_file(
                    footage,
                    variables.get("mediaStart", 0),
                    scene["duration"]
                )

        if variables.get("mediaPath"):
            safe_path(
                root, variables["mediaPath"],
                f"{label}.mediaPath", stage == "render"
            )

    if "totalDuration" in data:
        total = number(data["totalDuration"], "totalDuration")
        require(
            abs(total - end) <= TOLERANCE,
            "Total duration conflicts with scene timings"
        )

    audio = data.get("audio", {})
    require(isinstance(audio, dict), "Invalid audio settings")

    for key in ("bgmPath", "transitionSfxPath"):
        if audio.get(key):
            safe_path(root, audio[key], key, stage == "render")

    for key in ("bgmVolume", "transitionSfxVolume"):
        if key in audio:
            require(
                number(audio[key], key) <= 1,
                f"{key}: gain exceeds 1"
            )

    effects = audio.get("sfx", [])
    require(isinstance(effects, list), "Invalid SFX list")

    for index, effect in enumerate(effects):
        label = f"sfx[{index}]"
        require(isinstance(effect, dict), f"{label}: invalid effect")
        safe_path(
            root, effect.get("path"), label, stage == "render"
        )
        require(
            number(effect.get("start"), label) < end,
            f"{label}: start outside project"
        )
        require(
            number(effect.get("volume", 0.45), label) <= 1,
            f"{label}: invalid gain"
        )

    return data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("project_dir")
    parser.add_argument(
        "--stage", choices=["draft", "render"], default="draft"
    )
    args = parser.parse_args()

    try:
        validate_project(args.project_dir, args.stage)
    except (ValueError, OSError, TypeError, RuntimeError) as exc:
        print(f"VALIDATION FAILED: {exc}", file=sys.stderr)
        return 1

    print(f"VALIDATION PASSED ({args.stage})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
