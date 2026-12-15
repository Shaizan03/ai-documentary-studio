#!/usr/bin/env python3
"""Sequential FFmpeg audio mixer: voiceover normalization, BGM ducking, and SFX."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
import tempfile

from validate_project import validate_project, safe_path, number


SKILL_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = SKILL_DIR / "config" / "studio.config.json"


def run_cmd(cmd: list[str]) -> str:
    res = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=180)
    if res.returncode != 0:
        raise RuntimeError(f"Command failed ({' '.join(cmd)}):\n{res.stderr.strip()}")
    return res.stdout.strip()


def probe_duration(path: Path) -> float:
    out = run_cmd(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ]
    )
    return number(float(out), "Audio duration", 0.001)


def update_index_audio(index_path: Path, audio_rel_path: str, duration: float) -> None:
    html_text = index_path.read_text(encoding="utf-8")
    pattern = re.compile(r"(<!-- AUDIO_START -->)(.*?)(<!-- AUDIO_END -->)", re.DOTALL)
    if not pattern.search(html_text):
        raise ValueError("AUDIO_START / AUDIO_END markers not found in index.html")
    tag = (
        f'<audio id="master-audio" class="clip" src="{audio_rel_path}" '
        f'data-start="0" data-duration="{duration}" data-volume="1" preload="auto"></audio>'
    )
    updated = pattern.sub(rf"\1\n      {tag}\n      \3", html_text, count=1)
    index_path.write_text(updated, encoding="utf-8")



def measure_loudness(path):
    import math

    result = subprocess.run([
        "ffmpeg", "-nostdin", "-hide_banner",
        "-i", str(path),
        "-af", "loudnorm=I=-16:TP=-1:LRA=11:print_format=json",
        "-f", "null", "-"
    ], capture_output=True, text=True,
       check=True, timeout=120)

    matches = re.findall(
        r'\{[^{}]*"input_i"[^{}]*\}',
        result.stderr, re.DOTALL
    )

    if not matches:
        raise ValueError("FFmpeg loudness measurement unavailable")

    data = json.loads(matches[-1])

    def finite_value(key):
        value = float(data[key])
        return value if math.isfinite(value) else None

    return {
        "integratedLUFS": finite_value("input_i"),
        "truePeakDBTP": finite_value("input_tp"),
        "loudnessRangeLU": finite_value("input_lra")
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Mix voiceover, licensed BGM, and SFX via FFmpeg.")
    parser.add_argument("--project", required=True, help="Path to documentary project folder")
    args = parser.parse_args()

    project_dir = Path(args.project).resolve()
    manifest_path = project_dir / "project.json"
    index_path = project_dir / "index.html"
    license_log_path = project_dir / "LICENSE_LOG.md"

    if not manifest_path.exists():
        print(f"ERROR: Missing project.json in {project_dir}", file=sys.stderr)
        return 1

    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    audio_cfg = config["audio"]
    manifest = validate_project(project_dir, stage="render")
    index_path = safe_path(project_dir, "index.html", "Index", True)
    license_log_path = safe_path(
        project_dir, "LICENSE_LOG.md", "License log"
    )

    index_text = index_path.read_text(encoding="utf-8")
    if not re.search(
        r"<!-- AUDIO_START -->.*?<!-- AUDIO_END -->",
        index_text,
        re.DOTALL,
    ):
        raise ValueError("Missing index audio markers")

    scenes = manifest.get("scenes", [])
    total_dur = round(
        scenes[-1]["start"] + scenes[-1]["duration"], 3
    )

    final_master = safe_path(
        project_dir,
        "assets/audio/master_mix.mp3",
        "Master audio output"
    )

    with tempfile.TemporaryDirectory(
        prefix=".mix-stage-", dir=project_dir
    ) as temp:
        audio_dir = Path(temp)
        voice_wav = audio_dir / "_voice_track.wav"
        master_mp3 = audio_dir / "master_mix.mp3"

        # 1. Assemble sequential voiceover track onto silent bed
        voice_inputs: list[tuple[Path, float]] = []
        for scene in scenes:
            rel = scene.get("audioPath")
            if rel:
                fp = safe_path(
                    project_dir, rel, "Narration audio", True
                )
                actual_duration = probe_duration(fp)

                if actual_duration > scene["duration"] + 0.002:
                    raise ValueError(
                        f"{scene['id']}: narration exceeds scene duration"
                    )

                voice_inputs.append((fp, float(scene["start"])))

        if not voice_inputs:
            print("No scene voiceover files found; generating silent track.")
            run_cmd(
                [
                    "ffmpeg",
                    "-y",
                    "-f",
                    "lavfi",
                    "-i",
                    "anullsrc=r=48000:cl=stereo",
                    "-t",
                    str(total_dur),
                    "-c:a",
                    "pcm_s16le",
                    str(voice_wav),
                ]
            )
        else:
            cmd = ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
            filter_parts = [f"[0:a]atrim=0:{total_dur}[base]"]
            mix_labels = ["[base]"]
            for idx, (fp, start_s) in enumerate(voice_inputs, start=1):
                cmd.extend(["-i", str(fp)])
                delay_ms = max(0, int(round(start_s * 1000)))
                lbl = f"v{idx}"
                filter_parts.append(
                    f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={delay_ms}|{delay_ms}[{lbl}]"
                )
                mix_labels.append(f"[{lbl}]")

            n_inputs = len(mix_labels)
            target_lufs = audio_cfg["targetVoiceLUFS"]
            filter_parts.append(
                f"{''.join(mix_labels)}amix=inputs={n_inputs}:duration=first:normalize=0,"
                f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11[vnorm]"
            )
            cmd.extend(["-filter_complex", ";".join(filter_parts), "-map", "[vnorm]", "-t", str(total_dur), str(voice_wav)])
            run_cmd(cmd)

        # 2. Optional licensed BGM with sidechain ducking
        bgm_rel = (manifest.get("audio") or {}).get("bgmPath", "").strip()
        sfx_list = (manifest.get("audio") or {}).get("sfx", [])
        license_text = license_log_path.read_text(encoding="utf-8") if license_log_path.exists() else ""

        current_mix = voice_wav
        if bgm_rel:
            bgm_path = safe_path(project_dir, bgm_rel, "BGM", True)
            if not bgm_path.exists():
                print(f"ERROR: Configured bgmPath not found: {bgm_path}", file=sys.stderr)
                return 1
            if bgm_rel not in license_text and bgm_path.name not in license_text:
                print(
                    f"WARNING: BGM '{bgm_rel}' is not logged in LICENSE_LOG.md. Log its license before publishing!"
                )

            bgm_gain = float((manifest.get("audio") or {}).get("bgmVolume", audio_cfg["bgmGainWhenSpeaking"]))
            fade_in = float(audio_cfg["fadeInSeconds"])
            fade_out = float(audio_cfg["fadeOutSeconds"])
            fade_out_start = max(0.0, total_dur - fade_out)
            ducked_wav = audio_dir / "_ducked_mix.wav"

            filter_bgm = (
                f"[0:a]asplit=2[vo_main][vo_sc];"
                f"[1:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{total_dur},"
                f"loudnorm=I={audio_cfg['targetBgmPreDuckLUFS']}:TP=-3:LRA=11,aresample=48000,"
                f"volume={bgm_gain},afade=t=in:st=0:d={fade_in},afade=t=out:st={fade_out_start}:d={fade_out}[bgm_bed];"
                f"[bgm_bed][vo_sc]sidechaincompress=threshold=0.02:ratio=6:attack=40:release=400[bgm_ducked];"
                f"[vo_main][bgm_ducked]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.794328:level=0[out]"
            )
            run_cmd(
                [
                    "ffmpeg",
                    "-y",
                    "-i",
                    str(current_mix),
                    "-stream_loop",
                    "-1",
                    "-i",
                    str(bgm_path),
                    "-filter_complex",
                    filter_bgm,
                    "-map",
                    "[out]",
                    "-t",
                    str(total_dur),
                    str(ducked_wav),
                ]
            )
            current_mix = ducked_wav

        # 3. Optional SFX overlays
        valid_sfx = []
        for item in sfx_list:
            sp = safe_path(project_dir, item["path"], "SFX", True)
            if sp.exists():
                if item["path"] not in license_text and sp.name not in license_text:
                    print(f"WARNING: SFX '{item['path']}' is not logged in LICENSE_LOG.md.")
                valid_sfx.append((sp, float(item.get("start", 0.0)), float(item.get("volume", audio_cfg["sfxDefaultGain"]))))

        if valid_sfx:
            sfx_wav = audio_dir / "_sfx_mix.wav"
            cmd = ["ffmpeg", "-y", "-i", str(current_mix)]
            fparts = []
            labels = ["[0:a]"]
            for idx, (sp, st, vol) in enumerate(valid_sfx, start=1):
                cmd.extend(["-i", str(sp)])
                dms = max(0, int(round(st * 1000)))
                fparts.append(
                    f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume={vol},adelay={dms}|{dms}[sx{idx}]"
                )
                labels.append(f"[sx{idx}]")
            fparts.append(
                f"{''.join(labels)}amix=inputs={len(labels)}:duration=first:normalize=0,alimiter=limit=0.794328:level=0[out]"
            )
            cmd.extend(["-filter_complex", ";".join(fparts), "-map", "[out]", "-t", str(total_dur), str(sfx_wav)])
            run_cmd(cmd)
            current_mix = sfx_wav

        # 4. Final encode to master_mix.mp3 & cleanup temps
        run_cmd(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(current_mix),
                "-af",
                "loudnorm=I=-16:TP=-2:LRA=11,aresample=48000",
                "-c:a",
                "libmp3lame",
                "-b:a",
                "192k",
                "-ar",
                "48000",
                "-ac",
                "2",
                str(master_mp3),
            ]
        )

        for tmp in ["_voice_track.wav", "_ducked_mix.wav", "_sfx_mix.wav"]:
            tmp_path = audio_dir / tmp
            if tmp_path.exists():
                tmp_path.unlink()

        measurements = measure_loudness(master_mp3)

        print("FINAL AUDIO MEASUREMENTS:")
        print(json.dumps(measurements, indent=2))

        peak = measurements["truePeakDBTP"]
        loudness = measurements["integratedLUFS"]

        if peak is not None and peak > -1.0:
            raise ValueError("Final audio exceeds -1 dBTP")

        if loudness is not None and abs(loudness + 16) > 2:
            print("WARNING: Final loudness outside target tolerance")

        final_dur = probe_duration(master_mp3)

        if abs(final_dur - total_dur) > 0.15:
            raise ValueError(
                f"Master duration mismatch: {final_dur:.3f}s "
                f"vs expected {total_dur:.3f}s"
            )

        run_cmd([
            "ffmpeg", "-v", "error", "-xerror",
            "-i", str(master_mp3), "-f", "null", "-"
        ])

        staged_index = audio_dir / "index.html"
        staged_index.write_text(index_text, encoding="utf-8")

        update_index_audio(
            staged_index,
            "assets/audio/master_mix.mp3",
            round(min(total_dur, final_dur), 3)
        )

        final_master.parent.mkdir(parents=True, exist_ok=True)
        master_mp3.replace(final_master)
        staged_index.replace(index_path)

        print(f"Created mixed audio: {final_master} ({final_dur:.2f}s)")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, TypeError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
