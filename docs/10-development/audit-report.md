# Audit register — 2026-12-13
Static review of ten scripts, eighteen template files, documentation and Skylab records; five existing MP4 metadata inspections. Findings are not all confirmed runtime bugs. No new renders or code changes during audit.

| ID | Finding | Priority |
|---|---|---|
| AUD-001 | README/SKILL outdated landscape default | High |
| AUD-002 | Conflicting format defaults | High |
| AUD-003 | Instagram undocumented | Medium |
| AUD-004 | Media/audio scripts undocumented | Medium |
| AUD-005 | Research timing conflicts with 35s | Medium |
| AUD-006 | Long-form status undocumented | Medium |
| AUD-007 | Windows Hindi encoding undocumented | Medium |
| AUD-008 | Style usage/testing undocumented | Medium |
| AUD-009 | Voice rates inconsistent | Low |
| AUD-010 | Formal docs missing | High |
| AUD-011 | Render duration cap not enforced | High |
| AUD-012 | License allowlist missing | High |
| AUD-013 | Unknown license statuses accepted | High |
| AUD-014 | Voice clearance lacks evidence | High |
| AUD-015 | Output path containment missing | Medium |
| AUD-016 | Temporary render cleanup incomplete | Medium |
| AUD-017 | Snapshots optional | Medium |
| AUD-018 | Probe not compared to manifest | Medium |
| AUD-019 | Central manifest validation absent | High |
| AUD-020 | Scene ID/path containment absent | High |
| AUD-021 | NASA automatically verified | High |
| AUD-022 | Local media defaults CC0 | High |
| AUD-023 | Partial downloads retained | High |
| AUD-024 | Missing narration silently skipped | High |
| AUD-025 | Raw JSON token replacement | Medium |
| AUD-026 | Subtitle limits inconsistent | Medium |
| AUD-027 | Duration cap checked after writes | Medium |
| AUD-028 | Vertical opacity transition identical | Medium |
| AUD-029 | BGM ignores style | Medium |
| AUD-030 | Transition SFX not consumed | Medium |
| AUD-031 | Duplicate licensing logic | Medium |
| AUD-032 | Duplicate theme generation | Low |
| AUD-033 | Image height cap ignored | Medium |
| AUD-034 | Metadata labels sources verified | Medium |
| AUD-035 | FFmpeg timeout absent | Medium |
| AUD-036 | Outputs overwritten | Medium |
| AUD-037 | Hardcoded chart data | High |
| AUD-038 | Illustrative map geometry | High |
| AUD-039 | Unsupported default verification claims | High |
| AUD-040 | Video sync unverified | High |
| AUD-041 | Hardcoded scene durations | Medium |
| AUD-042 | Media theme markers absent | Medium |
| AUD-043 | Conflicting vertical CSS | Medium |
| AUD-044 | CDN/font reproducibility | Medium |
| AUD-045 | Landscape aspect ratio absent | Medium |
| AUD-046 | Instagram manifest absent | Medium |
| AUD-047 | Paused nested timelines | Medium |
| AUD-048 | English default narration | Medium |
| AUD-049 | No complete dependency lock | Medium |
| AUD-050 | Fixed snapshot timestamps | Low |
| AUD-051 | Skylab placeholder source | High |
| AUD-052 | Source references not validated | High |
| AUD-053 | NASA photo rights unresolved | High |
| AUD-054 | TTS rights unresolved | High |
| AUD-055 | Font rights undocumented | Medium |
| AUD-056 | License rows outside table | Medium |
| AUD-057 | Absolute SFX timestamps stale risk | Medium |
| AUD-058 | No regression suite identified | High |
| AUD-059 | No manifest/output comparison | Medium |
| AUD-060 | Playback acceptance undocumented | High |
| AUD-061 | Style benchmarks absent | Medium |

Evidence: uploaded studio-source-audit.txt, studio-template-audit.txt, studio-security-audit.txt, studio-testing-audit.txt and earlier documentation/inventory reports. Formal docs absent at audit time; local installation of this baseline pending. Full secret scan, visual playback and runtime reproduction pending. Findings 18 and 59 overlap; consolidate during implementation, retain IDs for traceability.
