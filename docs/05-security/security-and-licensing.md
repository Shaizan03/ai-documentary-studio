# Security and licensing
Treat manifest paths, media URLs, downloaded files and external service responses as untrusted. Future tasks must enforce project containment, safe IDs, download limits and cleanup, timeouts, input validation and safe output replacement. Do not store secrets in logs or source. Review staged files explicitly; ignore rules alone are insufficient. Do not disable Windows security or permanently bypass execution policy.

Publishing requires documented factual sources and asset-specific license evidence, attribution, voice permissions and font/dependency notices. NASA provenance alone does not establish unrestricted use. Do not default local media to CC0 or infer clearance from a status string. Edge-TTS commercial permission remains unresolved; do not bypass with --voice-cleared without evidence. Procedural audio is locally generated; record provenance. Current Skylab sources.md contains example.org placeholder; photograph is UNVERIFIED_BLOCKER; voice is NON_COMMERCIAL_DRAFT_WARNING. No public or monetized release until resolved. Source-only portfolio requires separate secret and rights review; no generated media or audio included.

## SEC-E Voice Licensing Assessment

Review date: 2026-12-13

### Edge-TTS

- Existing provider retained for local drafts.
- Commercial output rights remain unresolved.
- Software licensing does not establish service output rights.
- Publication restrictions remain active.

References:
- https://github.com/rany2/edge-tts
- https://www.microsoft.com/en-US/servicesagreement

### Piper

- Engine license: GPL-3.0-or-later.
- Voice models require individual licensing review.
- Training dataset and base-model ancestry must be checked.
- English candidates: en_US-joe-medium and en_US-mike-medium.
- Hindi and Hinglish suitability remains unresolved.
- No engine or model installed.

References:
- https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md
- https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md

### Other narration options

- eSpeak NG: deferred pending output-rights and quality review.
- Windows offline TTS: voice-specific rights unresolved.
- Self-recorded narration: preferred future option, subject
  to recording ownership, script rights and speaker consent.

### Engineering decision

Retain the existing draft narration workflow.
Do not bypass commercial publication restrictions.
Do not install new dependencies without approval.
Evaluate recorded narration support during the audio milestone.

### Limitations

No alternative provider has been installed or benchmarked.
No commercial voice clearance has been granted.
Actual memory, storage, speed and multilingual quality
remain unverified for alternative engines.


## SEC-001 implemented controls

- Approved HTTPS media hosts and redirect validation.
- Public DNS address checks and bounded downloads.
- 25 MiB media download limit.
- Temporary file cleanup and media decoding checks.
- Contained asset paths and reparse-point checks.
- Extended 13-column license evidence records.
- SHA-256 asset integrity validation.
- Strict license allowlist and status checks.
- Structural research and scene-source validation.
- Consistent research and licensing reports in exports.
- Draft production permitted with publication blockers.
- Assessment execution errors stop automated production.

These controls reduce risk but do not establish legal
clearance or independently verify factual claims.
