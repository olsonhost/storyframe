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

## 2026-12-10 — Source Material Import
- **Infrastructure:** Implemented `storyframe` Python package in `src/`.
    - Dependencies: `PyYAML`, `mysql-connector-python`, `python-dotenv`.
    - Secure TLS database connection module with identity verification.
    - Manifest loading and validation logic.
    - Manuscript inspection (word counts, checksums).
    - Audiobook inspection (FFprobe duration, codec, etc.).
- **CLI Commands:**
    - `python -m storyframe import lorelei` (supports `--dry-run`, `--verify`).
    - `python -m storyframe status lorelei` (inventory report).
- **Import Results:**
    - Successfully registered 6 books for project `lorelei`.
    - Total word count: 86,473 words.
    - Total duration: 09:34:54.
- **Verification:**
    - SHA-256 checksums verified for all source files.
    - Repeated import verified as idempotent.
    - Dry-run mode verified to perform no writes.
- **Notes:** Source import functionality brought forward from Phase 2.
