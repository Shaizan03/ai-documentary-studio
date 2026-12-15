import argparse
import json
import subprocess
from pathlib import Path
from license_evidence import register_asset

parser = argparse.ArgumentParser()
parser.add_argument("--project", required=True)
args = parser.parse_args()

project = Path(args.project).resolve()
audio = project / "assets/audio"
audio.mkdir(parents=True, exist_ok=True)


p = project / "project.json"
data = json.loads(p.read_text(encoding="utf-8"))

styles = json.loads(
    (Path(__file__).resolve().parents[1] / "config/styles.json")
    .read_text(encoding="utf-8")
)

profiles = {'cinematic': ('0.12*sin(2*PI*110*t)+0.08*sin(2*PI*164.81*t)+0.06*sin(2*PI*220*t)*(0.7+0.3*sin(2*PI*0.15*t))', 900), 'historical': ('0.10*sin(2*PI*130.81*t)*(0.8+0.2*sin(2*PI*0.25*t))+0.07*sin(2*PI*196*t)+0.04*sin(2*PI*261.63*t)', 700), 'investigative': ('0.12*sin(2*PI*82.41*t)*(0.55+0.45*sin(2*PI*1.2*t))+0.04*sin(2*PI*116.54*t)+0.025*sin(2*PI*164.81*t)', 650), 'educational': ('0.07*sin(2*PI*261.63*t)*exp(-3*mod(t,0.75))+0.06*sin(2*PI*329.63*t)*exp(-3*mod(t+0.375,0.75))+0.04*sin(2*PI*196*t)', 1400), 'modern_infographic': ('0.10*sin(2*PI*110*t)*exp(-5*mod(t,0.5))+0.06*sin(2*PI*220*t)*exp(-4*mod(t+0.25,0.5))+0.035*sin(2*PI*329.63*t)', 1600)}

style = data.get("style", "cinematic")

if style not in profiles or style not in styles:
    raise ValueError("Unsupported music style: " + str(style))

expression, cutoff = profiles[style]

source = f"aevalsrc='{expression}':s=48000:d=35"
filters = f"lowpass=f={cutoff},afade=t=in:d=2,afade=t=out:st=33:d=2"

output = audio / "cinematic_bgm.mp3"


subprocess.run([
    "ffmpeg", "-y", "-f", "lavfi", "-i",
    source,
    "-af", filters,
    "-ac", "2", "-b:a", "128k", str(output)
], check=True, timeout=120)

p = project / "project.json"
data = json.loads(p.read_text(encoding="utf-8"))
data.setdefault("audio", {})["bgmPath"] = "assets/audio/cinematic_bgm.mp3"
data["audio"]["bgmVolume"] = styles[style]["audio"]["bgmVolume"]
p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

register_asset(
    project,
    "assets/audio/cinematic_bgm.mp3",
    f"Original Procedural Score - {style}",
    "Local Procedural Synthesis",
    "",
    "Self-generated",
    "No",
    "PENDING_REVIEW",
    provenance=f"procedural:generate_bgm.py:lavfi-aevalsrc:{style}"
)

print("SUCCESS: Original background music generated and linked.")
