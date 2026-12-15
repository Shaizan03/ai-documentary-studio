# High-level design
Current architecture: local file-based orchestration, no database or custom server. Python scripts operate on generated project directories; HyperFrames renders HTML/CSS/GSAP compositions; FFmpeg processes audio/media and FFprobe inspects outputs. External dependencies: Edge-TTS online endpoint, Wikimedia/NASA media endpoints, Google Fonts and GSAP CDN, npm registry. These are trust boundaries; availability and rights are not guaranteed.

```mermaid
flowchart TD
 A[User and AI assistant] --> B[Initializer and templates]
 B --> C[project.json and research records]
 C --> D[Media acquisition]
 C --> E[Narration and captions]
 E --> F[Audio mixing]
 D --> G[Composition builder]
 E --> G
 F --> G
 G --> H[HyperFrames check and render]
 H --> I[MP4 and FFprobe]
 C --> J[Metadata exporter]
 C --> K[License verifier]
```
License verifier is currently separate, not an enforced render gate. Proposed future gate requires approval per task. Preserve both template profiles and one-worker execution. Generated projects are isolated from reusable skill source; do not modify existing demo as part of initializer. No architectural replacement approved.

## AUTO-001 orchestration layer

produce_documentary.py coordinates existing modular
scripts without replacing the file-based architecture.

Prepared project -> isolated working copy ->
sequential production -> verified draft package.

The original project is preserved. Existing output
directories are protected against overwrites.
No database, custom API or new dependency is introduced.
