# StoryFrame — Phase 0, Prompt 01
## API Research and Feasibility Preparation

Junie, we are beginning Phase 0 of StoryFrame. This is a research and preparation task, not production implementation.

### Project context

Before beginning, read the following project documents:

- `docs/0 - concept.md`
- `docs/ROADMAP.md`
- `docs/ARCHITECTURE.md`
- `docs/PROJECT_STATUS.md`
- `docs/DECISIONS.md`
- `docs/Phase 0/PLAN.md`

Inspect the existing repository and report any discrepancies between the proposed architecture and the existing directory structure. Do not delete or replace existing user files.

### Objective

Determine which commercially available or locally executable image-generation APIs are suitable for StoryFrame's intended automated illustrated audiobook production pipeline.

We are particularly concerned with character consistency, multiple established characters appearing together in a single image, and the ability to manage visual references entirely through programmatic interfaces.

### Task 1 — Provider research

Investigate the current official API documentation for:

- Fliki
- OpenAI image generation
- Google Gemini image generation
- ComfyUI, as an optional local alternative

For each provider, record official documentation URLs, access dates, relevant model identifiers and known limitations.

Distinguish documented capabilities from inferred capabilities and unknowns.

If you cannot access current external documentation, report that limitation explicitly. Do not invent or assume API capabilities.

### Task 2 — Capability comparison

Produce a provider capability matrix covering:

- Standalone still-image generation.
- Reference-image inputs.
- Multiple reference images per request.
- Multiple established characters in one generated image.
- Persistent character profiles, where available.
- Character costume and appearance variants.
- Supported resolutions and aspect ratios.
- Synchronous versus asynchronous generation.
- Remote job identifiers and status retrieval.
- Generated image retrieval and local storage.
- API usage and billing information.
- Credit or token consumption.
- Rate limits and quotas.
- Data retention and applicable usage rights.
- Published generation costs.

Be particularly careful to distinguish features available through a provider's consumer application from features exposed through its API.

As a secondary research item, investigate ElevenLabs forced alignment capabilities, including limitations on audio duration and file size.

### Task 3 — Design a controlled experiment

Recommend one or two image-generation providers for our initial experiment.

Propose a small reproducible experiment involving Lorelei, Blackrush, Ebony, the Javelin and one established location.

The experiment should evaluate:

- Single-character identity consistency.
- Multiple-character identity consistency.
- Character variants and costume changes.
- Different camera angles.
- Different lighting conditions.
- Character interactions with established vehicles and locations.
- Consistency across independent generation requests.

Propose an initial sample count, estimated costs, evaluation criteria and stopping rules.

We anticipate eventually generating approximately 20–30 experimental images, but the initial paid batch should be small enough to evaluate before authorizing additional expenditure.

### Task 4 — Local environment assessment

Using read-only commands where possible, determine whether the local development environment has the necessary prerequisites, including Python and FFmpeg.

Recommend any additional prerequisites, but do not install them during this step.

### Task 5 — Documentation

Create the following documents:

- `docs/Phase 0/API_FEASIBILITY.md`
- `docs/Phase 0/EXPERIMENT_PLAN.md`

Update:

- `docs/Phase 0/NOTES.md`
- `docs/PROJECT_STATUS.md`

Do not mark Phase 0 as complete.

### Constraints

Do not perform any paid API calls.

Do not generate images.

Do not upload reference photographs.

Do not install dependencies.

Do not create production infrastructure or implement the full StoryFrame application.

Do not disclose or request API credentials in the conversation. Future credentials will be supplied through local environment variables.

No image-generation provider should be considered permanently selected until we have reviewed actual experimental results.

### Completion response

Provide a concise implementation report containing:

- Research findings.
- Documents created or modified.
- Local environment checks actually performed.
- Assumptions and unknowns.
- Identified blockers.
- Recommended provider candidates.
- Recommended next implementation step.

Distinguish verified documentation findings from actual runtime experiments.

Preserve all existing project files and report any conflicts rather than overwriting existing work without justification.