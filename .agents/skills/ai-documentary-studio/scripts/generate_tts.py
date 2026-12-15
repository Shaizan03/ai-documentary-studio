#!/usr/bin/env python3
"""Sequential Edge-TTS voiceover + synchronized SRT/JSON subtitle generator."""

import argparse
import math
import shutil
import tempfile
import asyncio
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import edge_tts

from validate_project import validate_project, safe_path, number


SKILL_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = SKILL_DIR / "config" / "studio.config.json"


def format_srt_time(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hours, rem = divmod(ms_total, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def probe_duration(media_path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(media_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=60)
    if res.returncode != 0 or not res.stdout.strip():
        raise RuntimeError(f"ffprobe failed for {media_path}: {res.stderr.strip()}")
    return float(res.stdout.strip())



def group_events_to_cues(
    events, fallback_text, audio_duration,
    max_words, max_chars,
    min_duration=0.6, max_duration=3.5
):
    import unicodedata

    words = fallback_text.split()
    if not words:
        return []

    if not math.isfinite(audio_duration) or audio_duration <= 0:
        raise ValueError("Invalid audio duration")

    if max_words < 1 or max_chars < 1:
        raise ValueError("Invalid caption limits")

    if not 0 < min_duration <= max_duration:
        raise ValueError("Invalid caption duration limits")

    def key(text):
        text = unicodedata.normalize("NFC", text).casefold()
        return "".join(
            c for c in text
            if not unicodedata.category(c).startswith("P")
        )

    def size(text):
        return len(text.encode("utf-16-le")) // 2

    boundaries = [
        e for e in events
        if e.get("type") == "WordBoundary"
        and e.get("text", "").strip()
    ]

    measured = (
        len(boundaries) == len(words)
        and all(
            key(e["text"]) == key(w)
            and 0 <= e["start"] < e["end"] <= audio_duration
            for e, w in zip(boundaries, words)
        )
        and all(
            a["end"] <= b["start"]
            for a, b in zip(boundaries, boundaries[1:])
        )
    )

    if measured:
        timings = [
            (e["start"], e["end"]) for e in boundaries
        ]
        print("  Caption timing: measured word boundaries")
    else:
        timings = [
            (audio_duration * i / len(words),
             audio_duration * (i + 1) / len(words))
            for i in range(len(words))
        ]
        print("  WARNING: Caption timing estimated; incomplete word alignment")

    cues = []
    i = 0

    while i < len(words):
        j = i + 1

        if size(words[i]) > max_chars:
            raise ValueError("Single word exceeds caption character limit")

        while j < len(words):
            candidate = " ".join(words[i:j + 1])

            if (
                j - i + 1 > max_words
                or size(candidate) > max_chars
                or timings[j][1] - timings[i][0] > max_duration
            ):
                break

            j += 1

        start = timings[i][0]
        end = timings[j - 1][1]

        if end - start > max_duration:
            raise ValueError("Single word exceeds caption duration limit")

        next_start = (
            timings[j][0] if j < len(words)
            else audio_duration
        )

        end = min(
            next_start,
            start + max_duration,
            max(end, start + min_duration)
        )

        cue = {
            "start": round(start, 3),
            "end": round(end, 3),
            "text": " ".join(words[i:j])
        }

        if cue["end"] <= cue["start"]:
            raise ValueError("Caption interval too short")

        if cue["end"] - cue["start"] < min_duration - 0.001:
            print("  WARNING: Short caption retained to preserve text and timing")

        cues.append(cue)
        i = j

    return normalize_cues(cues, audio_duration)


def normalize_cues(cues, audio_duration):
    result = []

    for item in cues:
        cue = dict(item)

        if not (
            0 <= cue["start"] < cue["end"]
            <= audio_duration + 0.001
        ):
            raise ValueError("Invalid caption interval")

        if result and cue["start"] < result[-1]["end"]:
            raise ValueError("Overlapping captions")

        result.append(cue)

    return result



def resolve_voice_settings(manifest, config):
    language = manifest["language"]
    settings = config["voices"][language]

    return (
        manifest.get("voice") or settings["male_documentary"],
        manifest.get("rate") or settings["defaultRate"],
        manifest.get("pitch") or settings["defaultPitch"]
    )


def validate_tts_request(text, voice, rate, pitch):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Narration must contain text")

    if "\ufffd" in text or re.search(r"\?{3,}", text):
        raise ValueError("Possible narration encoding corruption")

    if any(ord(c) < 32 and c not in "\n\r\t" for c in text):
        raise ValueError("Invalid narration control character")

    if not isinstance(voice, str) or not re.fullmatch(
        r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]+)+Neural", voice
    ):
        raise ValueError("Invalid TTS voice identifier")

    for value, unit, limit in [
        (rate, "%", 100),
        (pitch, "Hz", 100)
    ]:
        if not isinstance(value, str) or not re.fullmatch(
            r"[+-]\d+" + unit, value
        ):
            raise ValueError("Invalid TTS parameter")

        if abs(int(value[:-len(unit)])) > limit:
            raise ValueError("TTS parameter outside supported range")


async def synthesize_scene(
    text: str, voice: str, rate: str, pitch: str, out_mp3: Path
) -> list[dict]:
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    events: list[dict] = []
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    with out_mp3.open("wb") as audio_file:
        async for chunk in communicate.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                audio_file.write(chunk["data"])
            elif ctype in ("WordBoundary", "SentenceBoundary"):
                offset_s = float(chunk["offset"]) / 10_000_000.0
                dur_s = float(chunk["duration"]) / 10_000_000.0
                events.append(
                    {
                        "type": ctype,
                        "start": offset_s,
                        "end": offset_s + dur_s,
                        "text": chunk.get("text", ""),
                    }
                )
    if not out_mp3.exists() or out_mp3.stat().st_size == 0:
        raise RuntimeError(f"Edge-TTS produced empty audio file: {out_mp3}")
    return events


def synthesize_with_retry(
    text: str, voice: str, rate: str, pitch: str, out_mp3: Path, retries: int = 3
) -> list[dict]:
    validate_tts_request(text, voice, rate, pitch)

    if not isinstance(retries, int) or not 1 <= retries <= 3:
        raise ValueError("Invalid retry count")

    last_err: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            return asyncio.run(
                asyncio.wait_for(
                    synthesize_scene(text, voice, rate, pitch, out_mp3),
                    timeout=90
                )
            )
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            if attempt < retries:
                wait = attempt * 2
                print(f"  [retry {attempt}/{retries}] Edge-TTS error ({exc}); waiting {wait}s...")
                time.sleep(wait)
    raise RuntimeError(f"Edge-TTS failed after {retries} attempts: {last_err}")


def write_srt(cues: list[dict], srt_path: Path) -> None:
    lines = []
    for idx, cue in enumerate(cues, start=1):
        lines.append(str(idx))
        lines.append(f"{format_srt_time(cue['start'])} --> {format_srt_time(cue['end'])}")
        lines.append(cue["text"])
        lines.append("")
    srt_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Edge-TTS voiceovers and subtitles.")
    parser.add_argument("--project", required=True, help="Path to documentary project folder")
    parser.add_argument("--tail-pad", type=float, default=0.4, help="Padding after scene speech (seconds)")
    parser.add_argument(
        "--keep-duration",
        action="store_true",
        help="Do not auto-adjust scene durations to match voiceover length",
    )
    parser.add_argument(
        "--max-duration",
        type=float,
        default=None,
        help="Set a duration limit up to 35 seconds",
    )
    parser.add_argument(
        "--allow-over-limit",
        action="store_true",
        help="Deprecated: disabled under the current hardware profile",
    )
    args = parser.parse_args()

    project_dir = Path(args.project).resolve()
    manifest_path = project_dir / "project.json"
    if not manifest_path.exists():
        print(f"ERROR: Missing project.json in {project_dir}", file=sys.stderr)
        return 1

    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    sub_cfg = config["subtitles"]
    max_dur = float(args.max_duration or config["videoDefaults"].get("maxDocumentaryDurationSeconds", 35))
    manifest = validate_project(project_dir, stage="draft")

    if args.allow_over_limit:
        raise ValueError("--allow-over-limit is disabled for this profile")

    number(args.tail_pad, "Tail padding")
    number(max_dur, "Duration limit", 0.001)

    max_dur = min(
        max_dur,
        35.0,
        manifest["video"].get("maxDurationSeconds", 35.0)
    )

    voice, rate, pitch = resolve_voice_settings(manifest, config)

    with tempfile.TemporaryDirectory(
        prefix=".tts-stage-", dir=project_dir
    ) as temp:
        staging = Path(temp)

        audio_dir = staging / "assets" / "audio"
        subs_dir = staging / "assets" / "subtitles"
        audio_dir.mkdir(parents=True, exist_ok=True)
        subs_dir.mkdir(parents=True, exist_ok=True)

        global_cues: list[dict] = []
        cursor_time = 0.0

        for scene in manifest.get("scenes", []):
            scene_id = scene["id"]
            narration = (scene.get("narration") or "").strip()
            scene_voice = scene.get("voice") or voice
            scene_rate = scene.get("rate") or rate
            scene_pitch = scene.get("pitch") or pitch

            scene["start"] = round(cursor_time, 3)

            if not narration:
                scene.pop("audioPath", None)
                scene.pop("audioDuration", None)
                cursor_time += float(scene.get("duration", 5.0))
                continue

            out_mp3 = audio_dir / f"{scene_id}.mp3"
            print(f"[TTS] Generating {scene_id} ({scene_voice})...")
            events = synthesize_with_retry(narration, scene_voice, scene_rate, scene_pitch, out_mp3)
            audio_dur = number(
                probe_duration(out_mp3), "Narration duration", 0.001
            )

            if not args.keep_duration:
                target_dur = max(number(scene.get("minDuration", 0.0), "Minimum scene duration"), round(audio_dur + args.tail_pad, 2))
                scene["duration"] = target_dur
            elif audio_dur > float(scene.get("duration", 0.0)):
                raise ValueError(
                    f"{scene_id}: narration exceeds fixed scene duration"
                )

            scene["audioPath"] = f"assets/audio/{scene_id}.mp3"
            scene["audioDuration"] = round(audio_dur, 3)

            local_cues = group_events_to_cues(
                events=events,
                fallback_text=narration,
                audio_duration=audio_dur,
                max_words=sub_cfg["maxWordsPerCue"],
                max_chars=sub_cfg["maxCharsPerCue"],
                min_duration=sub_cfg["minCueDurationSeconds"],
                max_duration=sub_cfg["maxCueDurationSeconds"],
            )
            local_cues = normalize_cues(local_cues, audio_dur)
            write_srt(local_cues, subs_dir / f"{scene_id}.srt")

            for cue in local_cues:
                global_cues.append(
                    {
                        "sceneId": scene_id,
                        "start": round(cursor_time + cue["start"], 3),
                        "end": round(cursor_time + cue["end"], 3),
                        "duration": round(cue["end"] - cue["start"], 3),
                        "text": cue["text"],
                    }
                )

            cursor_time += float(scene["duration"])
            print(f"  OK: {out_mp3.name} ({audio_dur:.2f}s), {len(local_cues)} subtitle cues.")

        if cursor_time > max_dur + 1e-9:
            raise ValueError(
                f"Generated duration {cursor_time:.2f}s exceeds {max_dur:.2f}s"
            )

        write_srt(global_cues, subs_dir / "full.srt")
        (subs_dir / "cues.json").write_text(json.dumps(global_cues, indent=2, ensure_ascii=False), encoding="utf-8")
        manifest["totalDuration"] = round(cursor_time, 3)
        (staging / "project.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


        # Copy only referenced inputs needed for draft validation.
        for scene in manifest["scenes"]:
            rel = scene["composition"]
            source = safe_path(project_dir, rel, "Composition", True)
            destination = safe_path(staging, rel, "Composition")
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)

        validate_project(staging, stage="draft")

        # Resolve every destination before publishing any generated file.
        outputs = []
        for folder in (audio_dir, subs_dir):
            for source in folder.iterdir():
                if source.is_file():
                    rel = source.relative_to(staging).as_posix()
                    destination = safe_path(project_dir, rel, "Generated output")
                    outputs.append((source, destination))

        for source, destination in outputs:
            destination.parent.mkdir(parents=True, exist_ok=True)
            source.replace(destination)

        (staging / "project.json").replace(manifest_path)

    print(f"\nGenerated {len(global_cues)} total subtitle cues. Total duration: {cursor_time:.2f}s.")
    print("NOTE: Edge-TTS is for drafts/personal use; verify commercial licensing before monetizing.")

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, TypeError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
