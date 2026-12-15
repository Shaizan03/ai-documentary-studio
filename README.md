# AI Documentary Studio

[![CI](https://github.com/Shaizan03/ai-documentary-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/Shaizan03/ai-documentary-studio/actions/workflows/ci.yml)

![Python](https://img.shields.io/badge/Python-3.11-blue)
![Platform](https://img.shields.io/badge/Platform-Windows%2011-blue)
![HyperFrames](https://img.shields.io/badge/HyperFrames-0.10.40-purple)
![Tests](https://img.shields.io/badge/Local%20tests-235%20passed-brightgreen)
![Status](https://img.shields.io/badge/Status-Draft%20production-orange)

A lightweight, multilingual documentary draft-production
toolkit optimized for resource-constrained computers.

Designed for short-form video workflows, including
YouTube Shorts and Instagram Reels.

## Project Overview

AI Documentary Studio converts prepared documentary
scripts, research records and scene manifests into
rendered video drafts with narration, captions,
animated visuals, background music and sound effects.

The project emphasizes modular architecture,
low-memory rendering, automated validation,
reproducibility and evidence-based licensing checks.

## Key Features

- English, Hindi and Hinglish narration.
- Vertical and landscape video profiles.
- Five configurable documentary styles.
- Animated charts, coordinate maps and timelines.
- Photograph and short video integration.
- Word-aligned captions with estimated timing fallback.
- Procedural background music and sound effects.
- Audio normalization and loudness measurement.
- Automated MP4 rendering and media validation.
- YouTube and Instagram metadata generation.
- Research and licensing compliance reports.
- Bounded retries and source-project preservation.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Production orchestration and validation |
| HyperFrames | Composition rendering |
| HTML, CSS, JavaScript | Animated visual templates |
| GSAP | Visual animation |
| FFmpeg / FFprobe | Audio, media and output validation |
| Edge-TTS | Online draft narration |
| PowerShell | Windows rendering workflow |
| unittest | Automated regression testing |

## System Architecture

```mermaid
flowchart TD
    A[Prepared script and research] --> B[Manifest validation]
    B --> C[Narration and captions]
    C --> D[Music and sound effects]
    D --> E[Composition builder]
    E --> F[Audio mixer]
    F --> G[HyperFrames rendering]
    G --> H[FFprobe and decode validation]
    H --> I[Metadata export]
    I --> J[Compliance assessment]
    J --> K[Local documentary draft]
```

The architecture is modular and file-based.
No database or separate API server is required.

## Supported Video Profiles

| Profile | Resolution | Aspect ratio |
|---|---|---|
| Vertical | 720 x 1280 | 9:16 |
| Landscape | 1280 x 720 | 16:9 |

- Frame rate: 24 FPS.
- Output: H.264/AAC MP4.
- Maximum supported duration: 35 seconds.
- Rendering: single-worker, low-memory mode.

## Documentary Styles

- Cinematic
- Historical
- Investigative
- Educational
- Modern infographic

## Installation

Tested on Windows 11 with Python 3.11.9,
Node.js 24.21.0 and 8 GB RAM.

Install Python, Node.js and FFmpeg and ensure
their executables are available on PATH.

```powershell
python -m pip install edge-tts==7.4.2
npm install -g hyperframes@0.10.40
npx hyperframes@0.10.40 doctor
```

Internet access is required for online narration
and some browser dependencies.


## How to Use AI Documentary Studio

**[Open the complete interactive-style user guide](docs/07-user-guide/USER_GUIDE.md)**

| Step | Action |
|---|---|
| 1 | Choose a documentary topic |
| 2 | Prepare research and narration |
| 3 | Configure scenes, language and style |
| 4 | Run the production pipeline |
| 5 | Review the MP4, captions and metadata |

The guide includes workflow diagrams, expandable
instructions, examples and troubleshooting.

## Quick Start

From the repository root:

```powershell
$skill = "$PWD/.agents/skills/ai-documentary-studio"

python "$skill/scripts/init_project.py" --name my-short --title "My Documentary" --language en --format vertical --style cinematic
```

Prepare the generated project:

1. Edit project.json with narration and scene variables.
2. Record factual sources in sources.md.
3. Add required media and licensing evidence.
4. Review the project before production.

Run the production pipeline:

```powershell
python "$skill/scripts/produce_documentary.py" --project "./my-short"
```

The pipeline creates a separate my-short-produced
directory and preserves the source project.

## Repository Structure

```text
ai-documentary-studio/
|-- .agents/
|   +-- skills/
|       +-- ai-documentary-studio/
|           |-- config/
|           |-- references/
|           |-- resources/
|           +-- scripts/
|-- docs/
|-- tests/
|   +-- fixtures/
|-- AGENTS.md
|-- .gitignore
+-- README.md
```

## Testing

Run the automated test suite:

```powershell
python -m unittest discover -s tests
```

Recorded local release validation:

- 235 automated tests passed.
- 24 additional regression checks passed.
- All five styles tested across both video profiles.
- English, Hindi and Hinglish playback accepted.
- Independent synthetic test fixtures included.

These are recorded local results, not hosted CI results.

## Performance Benchmark

Test hardware: Intel Core i5-1235U, 8 GB RAM,
Windows 11 and integrated graphics.

| Metric | Recorded result |
|---|---|
| Fresh documentary duration | 8.96 seconds |
| Total production time | 78.04 seconds |
| Rendering time | 26.3 seconds |
| Output size | 0.48 MB |
| Integrated loudness | -16.95 LUFS |
| True peak | -4.50 dBTP |

This benchmark used one educational scene.
Performance varies by scene complexity and hardware.
Peak RAM consumption was not measured.

## Security and Licensing

The project includes path containment, bounded
downloads, media validation, source checks and
evidence-based asset licensing assessments.

Generated videos remain local drafts with publication
status BLOCKED_PENDING_REVIEW.

Research claims require independent human verification.
Commercial rights for online narration and generated
or downloaded assets require separate review.

No commercial clearance is implied by successful rendering.

## Known Limitations

- Autonomous topic research is not implemented.
- Script and source preparation require human input.
- Online narration requires network connectivity.
- Caption timing may be estimated.
- Female voice acceptance testing remains incomplete.
- Exact animation and sound-effect alignment may vary.
- 1080p and long-form production remain deferred.
- A comprehensive security audit has not been performed.

## Engineering Documentation

- [Product requirements](docs/01-requirements/PRD.md)
- [High-level design](docs/02-architecture/HLD.md)
- [Low-level design](docs/02-architecture/LLD.md)
- [Manifest contract](docs/03-data-contracts/project-manifest.md)
- [Workflow diagrams](docs/04-workflows/flowcharts.md)
- [Security and licensing](docs/05-security/security-and-licensing.md)
- [Testing strategy](docs/06-testing/test-plan.md)
- [Development roadmap](docs/10-development/roadmap.md)
- [Development tasks](docs/10-development/tasks.md)

## Author

**Shaizan Raza**

Computer Science and Engineering student
with a specialization in AI and Machine Learning.

- [GitHub](https://github.com/Shaizan03)
- [Portfolio](https://shaizan03.netlify.app/)

Developed as an AI-assisted software engineering
and multimedia automation portfolio project.

## License

Eligible original project code is licensed under the
[MIT License](LICENSE).

See [Third-Party Notices](THIRD_PARTY_NOTICES.md) for
external dependency terms and content restrictions.

## Contributing and Security

- [Contribution guidelines](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
