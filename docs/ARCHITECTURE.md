# StoryFrame — Architecture

Status: Proposed baseline, not an implementation report.

## Components
Python CLI; DigitalOcean managed MySQL persistence; filesystem artifacts; YAML configuration; environment-provided secrets; pluggable AI text, alignment, image and inspection adapters; FFmpeg renderer. Exact dependencies and versions are selected during implementation.

## Data flow
Import manuscript + narration → normalize and align → analyze canon and scenes → resolve approved visual assets → plan timed shots → compile prompts → authorize jobs → generate/version images → inspect/approve → render.

## Core entities
Projects, books, alignment artifacts, scenes, timeline shots, visual assets, asset revisions/references, jobs, attempts, generated images, approvals and usage ledger. Timeline shots and image versions are separate so reuse is possible. Initial schema implemented in Phase 0.

## Invariants
- Stable IDs and integer millisecond boundaries; complete non-overlapping timeline.
- Original sources immutable; derived data records source hashes and provenance.
- Manual prompt overrides survive replanning unless explicitly replaced.
- Job state and creative approval separate; approved version remains active during regeneration.
- Persist submission identity and distinguish unknown remote outcomes from confirmed failures.
- Budget reservations include in-flight work; costs may be estimates if provider lacks billing data.
- No secrets in logs, prompts, version control or saved reports.

## Proposed provider contract
Capability discovery/configuration, request submission, status retrieval where supported, result retrieval, usage extraction and typed errors. Preserve provider-specific options; do not assume all providers support persistent character profiles or identical pricing. Local asset registry remains authoritative.

## Rendering defaults
1920×1080, 16:9, H.264 MP4, 24 fps, stills, hard cuts, existing narration, no added music; configurable. Final render rejects unresolved shots. Preserve narration source; mux or encode as required.

## Implementation Status (Phase 0)
- **Database:** MySQL 8.4 on DigitalOcean, TLS-secured.
- **Python Package:** `storyframe` package located in `src/`.
- **Importer:** Generic source material importer supporting YAML manifests and SHA-256 change detection.
- **Media Processing:** FFprobe integrated for audio metadata extraction.
- **Image Generation:** Reusable provider-independent framework with Google Gemini integration.
- **Accounting:** Token-based cost estimation and usage tracking via `usage_ledger`.
