---
name: ai-documentary-studio
description: >-
  End-to-end modular documentary video studio using HyperFrames v0.10.40,
  Edge-TTS, FFmpeg/FFprobe, and GSAP for Windows 11 low-memory systems (8 GB RAM).
  Use this skill when researching a documentary topic, writing Hindi/English/Hinglish
  narration, generating Edge-TTS voiceovers and synchronized subtitles, animating
  cinematic scenes/maps/timelines/charts, mixing licensed audio, generating YouTube
  SEO metadata, or rendering 1280x720@24fps (with 1080p deferred) MP4 videos safely.
---

# AI Documentary Studio - User Guide

A lightweight documentary draft-production toolkit
for Windows 11, optimized for computers with 8 GB RAM.

## Requirements

Tested environment:
- Python 3.11.9
- Node.js 24.21.0
- npm 11.19.0
- HyperFrames 0.10.40
- Edge-TTS 7.4.2
- FFmpeg and FFprobe
- Internet access for narration and browser dependencies

No paid API, Docker or heavy local AI model is required.

## Installation

Install Python, Node.js and FFmpeg from their official
distribution channels and ensure they are on PATH.

From the repository root in PowerShell:

```powershell
python -m pip install edge-tts==7.4.2
npm install -g hyperframes@0.10.40
npx hyperframes@0.10.40 doctor
```

## Create a project

```powershell
$skill = "$PWD/.agents/skills/ai-documentary-studio"
python "$skill/scripts/init_project.py" --name my-short --title "My Documentary" --language en --format vertical --style cinematic
```

Languages: en, hi, hinglish.

Styles: cinematic, historical, investigative,
educational, modern_infographic.

## Prepare the documentary

Edit project.json with narration and scene variables.
Record factual sources in sources.md.
Record media provenance in LICENSE_LOG.md.
Supply any required photographs or video clips.

Research and script preparation require human input.
The producer does not independently research topics.

## Produce the draft

```powershell
python "$skill/scripts/produce_documentary.py" --project "./my-short"
```

Optional flags:
- --dry-run
- --no-bgm
- --no-sfx
- --quality
- --output-name

The producer creates a separate my-short-produced folder
and refuses to overwrite an existing destination.

## Supported output

- Default vertical: 720x1280, 9:16.
- Optional landscape: 1280x720, 16:9.
- 24 FPS, H.264/AAC MP4.
- Maximum duration: 35 seconds.
- One render worker, low-memory mode.
- Five visual styles and procedural music profiles.
- English, Hindi and Hinglish narration.
- SRT captions and mixed audio.
- YouTube and Instagram metadata.
- Production and compliance report.

1080p and long-form production remain deferred.

## Narration defaults

- English: en-US-AndrewMultilingualNeural.
- Hindi: hi-IN-MadhurNeural.
- Hinglish: en-US-AndrewMultilingualNeural.

Rates and pitches are defined in config/studio.config.json.
Save Hindi and Hinglish scripts as UTF-8.
Word timing may fall back to estimated caption timing.

## Troubleshooting

Run production sequentially.
Close unnecessary memory-intensive applications.
Do not delete recovery folders before inspecting them.
Use the current render wrapper rather than legacy
scene-by-scene rendering commands.

## Publication restrictions

All generated videos are local drafts.
Commercial voice and asset rights require independent review.
Research accuracy requires independent verification.
The current pipeline reports BLOCKED_PENDING_REVIEW.

No commercial clearance or guaranteed viral performance
is claimed.

See the root README and docs directory for architecture,
testing evidence and detailed limitations.
