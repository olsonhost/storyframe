# Phase 0 — Notes

## 2026-12-08 — API Research and Environment Assessment
- **API Research:** Investigated Fliki, OpenAI, Google Gemini, ComfyUI, and ElevenLabs. 
    - Google Gemini 3 (Imagen 3) is the strongest candidate for native multi-character consistency.
    - Fliki API lacks documented standalone image generation for "Character Library" subjects.
    - OpenAI GPT Image 2.0 (April 2026) supports reference images but Gemini's "Digital Persona" seems more robust for multi-subject.
    - ElevenLabs Forced Alignment is feasible for audio durations up to 10 hours.
- **Local Environment:** 
    - Python 3.14.2 found.
    - FFmpeg 8.1 found.
- **Discrepancies:**
    - Directory structure matches `0 - concept.md` section 13.
    - `bin/storyframe` script and `pyproject.toml` are currently missing (planned for Phase 1).
- **Next Step:** Propose disposable CLI probes for Gemini 3 experiment.

## 2026-12-09 — Database Initialization
- **Infrastructure:** Initialized `storyframe` database on DigitalOcean managed MySQL.
- **Implementation:** Created `scripts/create_storyframe_db.php`.
    - Supported modes: default (initialize), `--dry-run`, and `--verify`.
    - Verified connectivity with TLS using `ca-certificate.crt`.
- **Schema:** Created 12 tables: `projects`, `books`, `alignments`, `scenes`, `shots`, `assets`, `asset_references`, `shot_assets`, `images`, `jobs`, `job_attempts`, and `usage_ledger`.
- **Data:** Idempotently inserted the initial 'lorelei' project record.
- **Verification:** Successfully ran `--verify` and idempotency tests. Server version confirmed as 8.4.11.

## 2026-12-11 — Image Generation Experiments Infrastructure
- **Infrastructure:** Implemented reusable experiment framework in `src/storyframe/`.
    - **Provider:** Google Gemini integration using `google-genai` SDK.
    - **Abstractions:** `ImageProvider`, `GenerationRequest`, `GenerationResult`.
    - **Experiment Runner:** YAML-based definitions, offline validation, cost estimation.
    - **Accounting:** Token-based pricing and usage tracking in `usage_ledger`.
- **CLI Commands:**
    - `python -m storyframe experiment validate/run/list/show`.
    - `python -m storyframe usage lorelei`.
- **Verification:**
    - 6/6 automated tests passing for experiments.
    - Verified `001-lorelei-portrait` dry-run ($0.0738 estimated cost).
- **Findings:**
    - Gemini 3 models support `aspect_ratio` and `image_size` parameters.
    - Reference images are handled multimodal via `Part.from_bytes`.
    - Typo detected in user's experiment YAML (three-quarter.jpg vs .png).
