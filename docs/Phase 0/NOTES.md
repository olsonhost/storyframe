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
