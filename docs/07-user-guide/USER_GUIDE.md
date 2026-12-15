# AI Documentary Studio - How to Use

[Home](../../README.md) |
[Quick Start](#quick-start) |
[Styles](#documentary-styles) |
[Outputs](#generated-outputs) |
[Troubleshooting](#troubleshooting)

![Resolution](https://img.shields.io/badge/Resolution-720p-blue)
![FPS](https://img.shields.io/badge/FPS-24-blue)
![Languages](https://img.shields.io/badge/Languages-3-green)
![Styles](https://img.shields.io/badge/Styles-5-purple)
![Mode](https://img.shields.io/badge/Mode-Local%20Draft-orange)

## Studio capabilities

| Feature | Description |
|---|---|
| Shorts and Reels | Vertical 720 x 1280 |
| YouTube videos | Landscape 1280 x 720 |
| Narration | Hindi, English and Hinglish |
| Visuals | Photos, footage, charts, maps and timelines |
| Audio | Procedural music and sound effects |
| Captions | Synchronized subtitles |
| Metadata | YouTube SEO and Instagram captions |
| Rendering | Single-worker, low-memory production |

## Production workflow

```mermaid
flowchart TD
    A[Choose documentary topic] --> B[Research and write script]
    B --> C[Prepare scenes and media]
    C --> D[Validate project]
    D --> E[Generate narration and captions]
    E --> F[Music and sound effects]
    F --> G[Build and render video]
    G --> H[MP4 and social metadata]
    H --> I[Human review]
```

## Quick Start

### 1. Install requirements

Install Python 3.11, compatible Node.js and FFmpeg.
Ensure Python, Node.js, FFmpeg and FFprobe are on PATH.

```powershell
python -m pip install -r requirements.txt
npm install -g hyperframes@0.10.40
npx hyperframes@0.10.40 doctor
```

### 2. Create a documentary project

From the repository root:

```powershell
$skill = "$PWD/.agents/skills/ai-documentary-studio"

python "$skill/scripts/init_project.py" --name my-short --title "My Documentary" --language hi --format vertical --style cinematic
```

Use a disposable working copy or separate production
workspace rather than generating videos in a source-only
release repository.

### 3. Prepare the project

- Edit project.json with narration and scene variables.
- Record factual references in sources.md.
- Record asset provenance in LICENSE_LOG.md.
- Supply required photographs or footage.
- Save multilingual text using UTF-8.
- Review facts and estimated narration duration.

Research and script preparation may be assisted by
ChatGPT or Google Antigravity. The production engine
does not independently research topics.

### 4. Validate and produce

```powershell
python "$skill/scripts/produce_documentary.py" --project "./my-short" --dry-run

python "$skill/scripts/produce_documentary.py" --project "./my-short"
```

The producer preserves the source project and creates
a separate my-short-produced directory.

Existing output directories are protected against
overwriting.

## Documentary styles

| Style | CLI value | Suggested use |
|---|---|---|
| Cinematic | cinematic | Dramatic storytelling |
| Historical | historical | History and archival stories |
| Investigative | investigative | Factual investigations |
| Educational | educational | Science and explanations |
| Modern infographic | modern_infographic | Data and statistics |

## Narration settings

| Language | CLI value | Default male voice |
|---|---|---|
| English | en | AndrewMultilingualNeural |
| Hindi | hi | MadhurNeural |
| Hinglish | hinglish | AndrewMultilingualNeural |

Female voice presets are available but full acceptance
testing remains incomplete.

## Video settings

| Setting | Supported value |
|---|---|
| Format | vertical or landscape |
| Resolution | 720p |
| Frame rate | 24 FPS |
| Maximum duration | 35 seconds |
| Render workers | 1 |
| Memory mode | Low memory |

Actual duration depends on synthesized narration.
1080p and long-form production are deferred.

## Optional production controls

<details>
<summary>Expand optional commands</summary>

Disable background music:

```powershell
python "$skill/scripts/produce_documentary.py" --project "./my-short" --no-bgm
```

Disable sound effects:

```powershell
python "$skill/scripts/produce_documentary.py" --project "./my-short" --no-sfx
```

View all supported arguments:

```powershell
python "$skill/scripts/init_project.py" --help
python "$skill/scripts/produce_documentary.py" --help
```

Use a fresh project name for each production example
if its produced destination already exists.

</details>

## Generated outputs

| File | Purpose |
|---|---|
| renders/documentary_720p_looks.mp4 | Default rendered video |
| subtitles/full.srt | Captions |
| assets/audio/master_mix.mp3 | Mixed audio |
| exports/youtube_metadata.md | YouTube metadata |
| exports/youtube_metadata.json | Structured YouTube metadata |
| exports/instagram_caption.txt | Instagram caption |
| exports/instagram_caption.json | Structured Instagram metadata |
| production_report.json | Production and compliance report |

## Troubleshooting

<details>
<summary>Narration or internet errors</summary>

Check internet connectivity. Edge-TTS requires an
online service. Retry using the supported workflow.

</details>

<details>
<summary>High memory usage or rendering errors</summary>

Close unnecessary applications. Keep one render worker,
low-memory mode and the supported resolution.

Inspect recovery folders and error messages before
retrying. Do not delete working projects.

</details>

<details>
<summary>Hindi text displays question marks</summary>

Ensure scripts and JSON files use UTF-8 encoding.
Review narration text before starting production.

</details>

## Publication restrictions

Successful rendering does not establish publication rights.

All outputs remain local drafts with publication status
BLOCKED_PENDING_REVIEW.

Research accuracy, asset licensing, narration rights
and attribution require independent human review.

## Future development

A browser-based documentary creator is planned for a
future milestone. The existing Python engine will be
reused where practical.

No web server or graphical creator is included in the
current release.

See the [development roadmap](../10-development/roadmap.md).

[Back to repository](../../README.md)
