# StoryFrame — Image Generation Infrastructure

This document describes the image generation experiment framework implemented in Phase 0.

## 1. Architecture

The framework uses a provider-independent architecture to allow for future integration of multiple image generation services.

- **Base Abstraction:** `src/storyframe/providers/base.py` defines the `ImageProvider` abstract base class and common `GenerationRequest` and `GenerationResult` objects.
- **Provider Implementation:** `src/storyframe/providers/gemini.py` implements the Google Gemini provider.
- **Registry:** `src/storyframe/providers/registry.py` manages available providers.
- **Experiment Runner:** `src/storyframe/experiments/runner.py` handles loading, validating, and executing experiments.

## 2. Gemini Integration

- **SDK:** `google-genai` (Python)
- **API Method:** `client.models.generate_content` (Multimodal)
- **Supported Models:**
  - `gemini-3-pro-image`
  - `gemini-3.1-flash-image`
  - `gemini-3.1-flash-lite-image`
- **Supported Parameters:**
  - `aspect_ratio`: "1:1", "9:16", "16:9", "3:4", "4:3"
  - `image_size`: "512", "1K", "2K", "4K"

## 3. Configuration

Environment variables in `.env`:

- `GEMINI_API_KEY`: Required for live execution.
- `GEMINI_API_KEY_NAME`: Optional alias for usage reporting.

## 4. Experiment Definitions

Experiments are defined in YAML files located in `projects/{project_slug}/experiments/definitions/`.

Format Example:

```yaml
experiment_version: 1
project: lorelei
slug: 001-lorelei-portrait
name: Lorelei Character Identity Test
provider: gemini
model: gemini-3.1-flash-image
references:
  - path: assets/references/lorelei/portrait.jpg
    label: Lorelei facial identity
prompt: |
  Create a cinematic character portrait of Lorelei...
parameters:
  aspect_ratio: "16:9"
  image_size: "1K"
budget:
  max_requests: 1
  max_estimated_cost_usd: 0.50
```

## 5. CLI Commands

- **Validate:** `python -m storyframe experiment validate <project> <slug>`
- **Run:** `python -m storyframe experiment run <project> <slug_or_wildcard> [--execute]`
  - Supports wildcard patterns (e.g., `"0000-*"`). Patterns should be quoted to prevent shell expansion.
  - Executes multiple matching experiments sequentially.
- **List:** `python -m storyframe experiment list <project>`
- **Show:** `python -m storyframe experiment show <job_id>`
- **Usage:** `python -m storyframe usage <project>`

## 6. Output Structure

Generated images and metadata are stored in:
`projects/{project_slug}/experiments/results/{experiment_slug}/job-{job_id}/attempt-{attempt_number}/`

Files:
- `image-001.png` (or .jpg)
- `experiment.yaml` (copy of the definition)
- `request.json` / `response.json` (metadata)

## 7. Database Integration

The framework integrates with the following tables:
- `jobs`: Tracks the generation job.
- `job_attempts`: Tracks individual API requests.
- `images`: Records generated image metadata and local paths.
- `usage_ledger`: Records estimated and actual API usage costs.

## 8. Pricing and Cost Estimation

Pricing is configured in `config/pricing/{provider}.yaml`.
The framework calculates a conservative cost estimate before execution and enforces the budget defined in the experiment YAML.

## 9. Failure and Retry Handling

- Missing credentials or invalid inputs trigger validation failures.
- Timeouts and provider errors are recorded in `job_attempts`.
- **No automatic retries:** Paid generation requests must be re-authorized manually.

## 10. Live Experiment Authorization

To run the first live experiment for Lorelei:

1. Ensure `GEMINI_API_KEY` is set in `.env`.
2. Verify reference images are present in `projects/lorelei/assets/references/lorelei/`.
3. Execute the following command:

```powershell
python -m storyframe experiment run lorelei 001-lorelei-portrait --execute
```
