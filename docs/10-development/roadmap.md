# Approved roadmap
User approved roadmap and DOC-001 only on 2026-12-13. Subsequent tasks require approval.

| Phase | Scope |
|---|---|
| 1 | Documentation and repository safeguards |
| 2 | Manifest, path, timing, output validation |
| 3 | Security, downloads, source and rights verification |
| 4 | Safe zones, charts, maps, footage synchronization |
| 5 | Audio, captions, multilingual and style improvements |
| 6 | Regression tests, playback and benchmarks |
| 7 | Source-only repository and portfolio after review |

Keep existing architecture and hardware constraints. No new paid dependencies, no 1080p or long-form. Do not initialize Git or publish during DOC-001. Each task requires pre/post reports and task tracker updates.

## Approved roadmap amendment

AUTO-001 was explicitly approved after CORE-001
and before SEC-001.

Scope: unified production from a prepared project,
isolated execution, draft exports and recovery handling.

All subsequent implementation tasks require separate
approval.

## Milestone update - 2026-12-15

VIS-001 completed with limitations.
AUD-001-IMPL approved and Completed with limitations.
QA-001 and REL-001 remain Completed with limitations.

No paid dependencies or architecture replacement.
1080p and long-form remain deferred.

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

## QA-001 Completion Record

Status: Completed with limitations.

Acceptance evidence:
- QA-A: 76 reusable files backed up and verified.
- QA-B: Manifest validation and unsafe output rejection passed.
- QA-C: Strict licensing restrictions passed.
- QA-D: English, Hindi and Hinglish output integrity passed.
- QA-E: Fresh production performance benchmark passed.
- QA-F: Clean-template documentary production passed.
- QA-G: Final documentation and acceptance completed.
- 235 automated tests passed.
- 24 additional regression checks passed.
- All five fresh documentary playback checks accepted by user.
- Original documentary projects preserved.

Fresh production benchmark:
- Topic: The Moon - Our Cosmic Neighbor.
- Style: educational.
- Production time: 78.04 seconds.
- Render time: 26.3 seconds.
- Video duration: 8.958333 seconds.
- Video: 720x1280, 24 FPS, H.264/AAC.
- Video size: 0.48 MB.
- Integrated loudness: -16.95 LUFS.
- True peak: -4.5 dBTP.
- Free RAM before: 1096.91 MB.
- Free RAM after: 1478.21 MB.
- Disk change: 7.28 MB.
- Runtime and layout errors: zero.
- Text contrast: 20/20 checks passed.

Known limitations:
- Benchmark uses one scene; prior tests cover multi-scene projects.
- Peak RAM consumption was not measured.
- Four unused composition warnings are expected.
- Windows directory locks recovered through bounded retries.
- Snapshot validation is not mandatory.
- Standalone metadata export is not an atomic transaction.
- Security regression is not a comprehensive penetration test.
- Research accuracy requires independent human verification.
- Commercial voice and asset rights remain unresolved.
- Publication remains BLOCKED_PENDING_REVIEW.
- Autonomous topic research is not implemented.
- 1080p and long-form testing remain deferred.
- Legacy skill documentation requires release reconciliation.

Next milestone: REL-001.

## REL-001 - Private development preview v0.1.0

- Release date: 2026-12-15
- Source commit: 4f7ffa2
- Local automated tests: 235 passed
- GitHub Actions: successful cloud workflow
- CI status badge: added
- GitHub pre-release: published
- Repository visibility: private
- Original working projects: preserved
- Public distribution: pending template provenance review
- Commercial narration rights: unresolved
- Status: private release completed; public release pending

## Future milestone - WEB-001

Status: Deferred by user decision.

Future scope:
- Browser-based documentary creator.
- Reuse the existing Python production engine.
- Local API and project preparation interface.
- Production progress and browser video preview.
- Security, validation and integration testing.
- Evaluate deployment resources and hosting costs.

Architecture and implementation require fresh review
before development begins.

Current scope remains documentation and local
documentary production. No web application implemented.
