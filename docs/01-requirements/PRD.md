# Product requirements — approved scope baseline
Goal: create resource-efficient short documentaries for YouTube Shorts and Instagram Reels, with a source-code portfolio later.

| Requirement | Acceptance target | Current evidence |
|---|---|---|
| R01 vertical default | 720×1280, 24 FPS | rendered |
| R02 landscape optional | 1280×720, 24 FPS | rendered |
| R03 duration | ≤35 seconds | existing outputs pass; enforcement incomplete |
| R04 languages | Hindi, English, Hinglish | first two rendered; Hinglish pending |
| R05 styles | cinematic, historical, investigative, educational, modern infographic | configured; individual tests pending |
| R06 visuals | sourced photos, short footage, factual charts/maps/timelines | partial; footage pending |
| R07 audio | narration, captions, music, synchronized SFX | partial; listening pending |
| R08 social | hook within 3s, safe-zone captions, YouTube/Instagram metadata, watermark-free MP4 | metadata tested; visual acceptance pending |
| R09 resources | Windows 11, 8 GB, one worker, low memory, sequential, no paid APIs | prototype renders; memory pressure remains |
| R10 integrity | factual sources and rights evidence before publishing | blocked |

Out of scope: 1080p, long-form, database, custom API server, cloud infrastructure, paid services, heavy AI models. No guarantee of monetization or virality. Acceptance requires tests and human review, not merely successful render.

## AUTO-001 approved amendment

R11: Produce a complete local documentary draft from
a prepared project using one production command.

Acceptance: isolated source-preserving execution,
sequential stages, verified MP4, captions, audio,
social metadata, compliance status and failure recovery.

Autonomous research, automatic publishing and commercial
clearance are not part of AUTO-001.
