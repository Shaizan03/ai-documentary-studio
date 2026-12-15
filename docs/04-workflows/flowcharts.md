# Workflows
```mermaid
flowchart TD
 A[Research and script] --> B[Initialize and edit manifest]
 B --> C[Acquire media and record provenance]
 C --> D[Generate TTS and captions]
 D --> E[Generate optional music and SFX]
 E --> F[Build composition and mix audio]
 F --> G[Check and inspect snapshots]
 G --> H[Render one worker low memory]
 H --> I[Probe and playback review]
 I --> J[Export social metadata]
```
Proposed release gate (manual until implemented): validate research, asset rights, voice permissions, technical output and visual/audio quality. Any unresolved item blocks public release; local draft testing may continue. On error stop, preserve prior working output, record failure, fix only approved task and retest. No automatic upload.

## AUTO-001 automated production

```mermaid
flowchart TD
    A[Prepared project] --> B[Preflight]
    B --> C[Isolated copy]
    C --> D[TTS and captions]
    D --> E[Optional BGM and SFX]
    E --> F[Audio scheduling]
    F --> G[Build compositions]
    G --> H[Mix audio]
    H --> I[Render and verify]
    I --> J[Export metadata]
    J --> K[License review]
    K --> L[Finalize local draft]
    L --> M[Human playback and rights review]
```

Failures stop subsequent stages and retain the working
directory for recovery. No automatic public upload.
