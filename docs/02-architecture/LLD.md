# Low-level design — observed implementation
All scripts reside under `.agents/skills/ai-documentary-studio/scripts/`. Config and style presets live under `config/`; resources contain landscape and vertical templates. Each has index.html, project.json, package.json, hyperframes.json, source/license records and five scene compositions.

| Script | Responsibility | Known limitation |
|---|---|---|
| init_project.py | Copy template, substitute tokens, apply style | raw JSON substitution, no rollback |
| generate_tts.py | Online TTS, scene timing, SRT/JSON | late duration check, incomplete cue limits |
| build_subtitles_html.py | Inject scenes, captions, transitions | repeated composition duration mutation |
| fetch_media.py | Search/download/optimize/register | rights inference, partial files, path risks |
| generate_bgm.py | Procedural ambient score | fixed score, not style-specific |
| generate_sfx.py | Generate whoosh/reveal/tick | transition path not consumed automatically |
| mix_audio.py | Voice normalization, ducking, mix, inject audio | missing inputs silently skipped |
| render_studio.ps1 | Check/render, optional scene concat, probe | no strict compliance gate or manifest comparison |
| verify_licenses.py | Scan log and selected asset folders | trusts status labels; incomplete coverage |
| export_metadata.py | YouTube/Instagram exports | separate incomplete licensing checks |

HTML scene variables are passed through composition attributes; text uses textContent. GSAP timelines register in window.__timelines. Current charts and maps are placeholders; media video seeking unverified. Root and nested timelines are paused; compatibility needs targeted testing. Generated artifacts: assets/audio, assets/media, subtitles, renders, exports. Proposed validation and atomic writes are future tasks, not implemented.

## AUTO-001 implementation

New entry point: scripts/produce_documentary.py.

Responsibilities:
- Preflight manifest and prepared media validation.
- Safe output filename and destination checks.
- Isolated project copy.
- Sequential subprocess execution.
- Narration-dependent automatic SFX scheduling.
- Optional BGM and SFX controls.
- Existing renderer and metadata exporter integration.
- Draft-only licensing status.
- production_report.json generation.
- Windows directory-lock retries and recovery retention.

Existing custom SFX scheduling is replaced in the
isolated production copy. The original is unchanged.


## SEC-001 compliance integration

license_evidence.py handles evidence and asset integrity.
validate_sources.py checks research records and scene IDs.
verify_licenses.py assesses rights evidence.
export_metadata.py reuses strict compliance validators.
produce_documentary.py records detailed compliance results.

The existing modular file-based architecture is preserved.

## VIS-001 implementation

Both template profiles support dynamic charts,
coordinate schematics, timelines, photos and footage.

The shared validator checks visual data and video trim.
The builder applies five style-specific visual presets.

Production rendering disables frame extraction caching
and render-lock waiting by default.
Explicit cache directory overrides remain supported.

The existing file-based architecture is preserved.

## AUD-001-IMPL Completion Record

Status: Completed with limitations.

Implemented:
- English, Hindi and Hinglish narration.
- Language-specific voice defaults and request validation.
- Bounded TTS retries and synthesis timeouts.
- Word-boundary captions with estimated timing fallback.
- Caption length, duration and overlap validation.
- Five distinct procedural background music profiles.
- Scene-aware sound-effect scheduling.
- Stale sound-effect reset before automatic narration retiming.
- Background music normalization and final audio limiting.
- Integrated loudness and true-peak measurement.

Acceptance evidence:
- 235 automated tests passed.
- Hindi: 28.33 seconds, -16.49 LUFS, -2.49 dBTP.
- English: 20.00 seconds, -17.21 LUFS, -2.24 dBTP.
- Hinglish: 19.58 seconds, -16.40 LUFS, -2.57 dBTP.
- All three final videos: 720x1280, 24 FPS, H.264/AAC.
- Full media decoding passed.
- Manual multilingual playback accepted by the user.
- Permanent sound-effect timing fix verified.

Known limitations:
- Edge-TTS commercial rights remain unresolved.
- Online narration requires network connectivity.
- Female voices have not received full acceptance testing.
- Incomplete word boundaries use estimated caption timing.
- Exact sound-effect alignment with every animation is not guaranteed.
- Automatic production replaces existing sound-effect schedules.
- Individual listening acceptance for all five music styles is pending.
- Audio normalization uses single-pass processing.
- Loudness measurements are not yet included in every production report.
- Multilingual narration does not translate all visuals or metadata.
- Commercial publication remains BLOCKED_PENDING_REVIEW.
- 1080p and long-form testing remain deferred.

Next milestone: QA-001.
