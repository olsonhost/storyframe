# StoryFrame — Phase 0, Prompt 04 Response
## Image Generation Experiments Infrastructure

**Date:** December 11, 2026

### 1. Summary of Work

I have implemented a reusable, provider-independent image-generation experiment framework for StoryFrame. This framework allows for the definition, validation, and execution of image generation experiments using local reference images and text prompts. Google Gemini has been integrated as the first provider.

### 2. Files Created

- `src/storyframe/providers/base.py`: Abstract base classes for providers, requests, and results.
- `src/storyframe/providers/gemini.py`: Implementation of the Google Gemini provider using `google-genai`.
- `src/storyframe/providers/registry.py`: Registry for managing provider instances.
- `src/storyframe/experiments/runner.py`: Logic for loading, validating, and executing experiments.
- `src/storyframe/accounting/pricing.py`: Cost estimation and pricing logic.
- `config/pricing/gemini.yaml`: Detailed pricing data for Gemini image models.
- `tests/test_experiments.py`: Automated tests with mocked provider and database.
- `docs/IMAGE_GENERATION.md`: Comprehensive documentation of the framework.

### 3. Files Modified

- `requirements.txt`: Added `google-genai` and `Pillow`.
- `src/storyframe/__main__.py`: Extended CLI with `experiment` and `usage` commands.
- `docs/ARCHITECTURE.md`: Updated to include image generation and accounting components.
- `docs/DECISIONS.md`: Recorded decisions regarding Gemini, SDK choice, and Decimal usage.
- `docs/PROJECT_STATUS.md`: Updated with Phase 0 implementation completion.
- `docs/Phase 0/PLAN.md`: Updated execution status.
- `docs/Phase 0/EXPERIMENT_PLAN.md`: Updated status and objective.

### 4. Technical Details

- **SDK:** `google-genai` version 3.9.0.
- **Python Compatibility:** Verified on Python 3.14.2.
- **Provider API:** `client.models.generate_content` (Multimodal).
- **Verified Models:** `gemini-3-pro-image`, `gemini-3.1-flash-image`, `gemini-3.1-flash-lite-image`.
- **Pricing:** Based on documented token rates ($60/1M output tokens for images, $0.50/1M input tokens).
- **Database:** Full integration with `jobs`, `job_attempts`, `images`, and `usage_ledger`.

### 5. CLI Commands

- `python -m storyframe experiment validate lorelei 001-lorelei-portrait`
- `python -m storyframe experiment run lorelei 001-lorelei-portrait --dry-run`
- `python -m storyframe experiment run lorelei 001-lorelei-portrait --execute`
- `python -m storyframe experiment list lorelei`
- `python -m storyframe experiment show <job_id>`
- `python -m storyframe usage lorelei`

### 6. Automated Test Results

- **Experiment Tests:** 6/6 passing (validation, dry-run, mocked execution, path traversal protection).
- **Regression Tests:** Existing import and audio integration tests passing.

### 7. Verification and Dry-run

- **Lorelei Experiment:** `001-lorelei-portrait.yaml` was validated.
- **Cost Estimate:** The 11-reference experiment is estimated at approximately **$0.0738 USD**.
- **Found Issues:** A typo in the user-authored YAML was detected: `assets/references/lorelei/three-quarter.jpg` should be `.png`. Validation failed for this specific file until corrected.

### 8. Credential Availability

- `GEMINI_API_KEY` is currently missing from the environment. Dry-runs are functional, but live execution will fail until the key is provided.

### 9. Known Limitations

- **No batching:** Only one request per execution.
- **No auto-retries:** Manual intervention required for failures.
- **Simple cost estimation:** Estimates are based on character count for text and documented token counts for images.

### 10. Live Experiment Authorization

To execute the first live experiment for Lorelei, use the following command once the API key is configured:

```powershell
$env:PYTHONPATH="src"; python -m storyframe experiment run lorelei 001-lorelei-portrait --execute
```

### 11. Next Step

Review the generated images from the first live experiment and evaluate character consistency against the authoritative reference photographs. Proceed to Phase 1 (Environment & Core CLI) to build the production pipeline.
