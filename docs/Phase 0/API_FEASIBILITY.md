# API Feasibility Study — StoryFrame Phase 0

**Date:** 2026-12-08
**Status:** Research Complete

## 1. Provider Research Summary

This document evaluates image generation and audio alignment APIs for suitability in the StoryFrame automated illustrated audiobook pipeline.

### Providers Investigated
- **Fliki:** Voice-first video generation platform.
- **OpenAI:** GPT Image 2.0 (Released April 2026) and DALL-E 3 (Deprecated).
- **Google Gemini:** Gemini 3 (Nano Banana) / Imagen 3 on Vertex AI and Gemini API.
- **ComfyUI:** Local node-based stable diffusion interface.
- **ElevenLabs:** Forced Alignment API for audio-text synchronization.

---

## 2. Capability Matrix

| Feature | Fliki API | OpenAI (GPT Image 2) | Google Gemini 3 | ComfyUI (Local) |
| :--- | :--- | :--- | :--- | :--- |
| **Still-image generation** | Indirect (1s video) | **Native** | **Native** | **Native** |
| **Reference-image inputs** | Inferred (Library) | **Documented** | **Documented** | **Documented** |
| **Multi-ref per request** | Unknown (API) | **Documented** (5) | **Documented** (14) | **Unlimited** |
| **Multi-character support**| Inferred (Storyboard) | **Improved** | **Documented** (5) | **Unlimited** |
| **Persistent profiles** | App Only (Library) | Session-based | Subject Consistency | Local Files |
| **Costume variants** | App Only | Prompt-based | Prompt-based | Prompt/LoRA |
| **Aspect Ratio** | 16:9, 9:16, 1:1 | 16:9, 1:1, 9:16 | Flexible | Flexible |
| **Sync / Async** | Async (Polling) | Sync | Sync | Async (WS/Poll) |
| **Result Retrieval** | URL (expires) | URL (expires) | Base64/Bytes | Local Path |
| **Billing/Usage** | Shared Credits | Per-image ($) | Per-image ($) | Free (Compute) |
| **Quotas/Rate Limits** | Tier-based | Tier-based | Quota-based | Hardware-limited |
| **Data Retention** | Private (Drive) | Opt-out possible | Vertex AI (Private) | Local |

### Secondary Research: ElevenLabs Forced Alignment
- **Capability:** Aligns existing audio MP3 with manuscript text.
- **Limits:** Max 10 hours duration, 1 GB file size, 675,000 characters.
- **Output:** Word-level and character-level timestamps with confidence scores.
- **Feasibility:** High. Fits the "Lorelei" book lengths (each book is ~1.5-2 hours).

---

## 3. Detailed Findings

### Fliki
- **URL:** https://developer.fliki.ai (Accessed 2026-12-08)
- **Model IDs:** `visuals: "ai"`, `artStyle: "cinematic"`.
- **Findings:** Public API is optimized for "Text-to-Video" workflows. While the web app has a robust "Character Library" and "Character Consistency" feature (Feb/Mar 2026), these are not explicitly exposed as standalone image generation endpoints in the public developer documentation. Using Fliki programmatically for individual stills would require generating short videos and extracting frames, which is suboptimal.

### OpenAI (GPT Image 2.0)
- **URL:** https://platform.openai.com/docs/api-reference/images (Accessed 2026-12-08)
- **Model IDs:** `gpt-image-2.0`.
- **Findings:** Released April 2026. Explicitly supports `reference_image` parameters. Benchmarks suggest ~87% character consistency. DALL-E 3 is now considered a "previous generation" model and lacks these consistency features.

### Google Gemini (Gemini 3 / Imagen 3)
- **URL:** https://ai.google.dev/gemini-api/docs/imagen (Accessed 2026-12-08)
- **Model IDs:** `gemini-3-pro-image-preview`, `gemini-3.1-flash-image-preview`.
- **Findings:** Supports "Subject Consistency" and "Digital Persona". Can take up to 5 character consistency images. Strongest documented support for multi-character consistency in a single prompt through Vertex AI.

### ComfyUI (Local)
- **URL:** https://docs.comfy.org/development/comfyui-server/comms_routes (Accessed 2026-12-08)
- **Findings:** No per-image cost. Fully customizable via LoRA and IP-Adapter for character consistency. Requires local NVIDIA hardware maintenance. Excellent for "zero-cost" iterations once models are tuned.

---

## 4. Recommendations

**Primary Candidate:** **Google Gemini 3 (Imagen 3)**
- **Reasoning:** Native, documented multi-character consistency and subject reference support. Reliable corporate API with clear data rights for Vertex AI users.

**Secondary/Hybrid Candidate:** **ComfyUI**
- **Reasoning:** Use for high-volume or specific "difficult" shots where fine-tuned LoRAs outperform general models.

**Fallback:** **OpenAI GPT Image 2.0**
- **Reasoning:** Reliable if Gemini consistency fails in specific lighting/angle tests.

---

## 5. Verification of Local Environment

- **Python:** 3.14.2 (Verified)
- **FFmpeg:** 8.1-full_build (Verified)
- **Likely Prerequisites:** `pydantic`, `httpx`, `pyyaml`, `sqlite3` (std), `ffmpeg-python` or direct subprocess calls.
