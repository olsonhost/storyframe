# Prompt 01 — API research and feasibility preparation

Junie, we are beginning Phase 0 of StoryFrame. This is a research and preparation task, not production implementation.

Read `docs/0 - concept.md`, `docs/ROADMAP.md`, `docs/ARCHITECTURE.md`, `docs/PROJECT_STATUS.md`, `docs/DECISIONS.md`, and `docs/Phase 0/PLAN.md`. Inspect the existing repository and report discrepancies without deleting or replacing user files.

## Task
1. Investigate official current API documentation for Fliki, OpenAI image generation, Google Gemini image generation and optionally local ComfyUI. Record URLs, access dates, model identifiers and whether each claim is documented, inferred or unknown. If web access is unavailable, say so; do not invent current capabilities.
2. Produce a capability matrix covering standalone still-image generation, multiple input references and multiple characters, persistent profiles if available, costume variants, aspect ratio/resolution, synchronous/asynchronous behavior, result retrieval, usage/billing reporting, quotas, rate limits, data retention/rights terms and known costs. Distinguish application features from API features. Include ElevenLabs forced-alignment feasibility and long-audio limits as a secondary research item.
3. Recommend one or two candidates for the first experiment; explain trade-offs. Propose a small reproducible comparison with single-character, multi-character, variant and continuity tests. Include estimated cost range, uncertainty, sample count, evaluation rubric and stopping rules.
4. Inventory local Python and FFmpeg availability using read-only commands if possible. Identify likely prerequisites. Do not install packages or create production infrastructure in this step.
5. Save findings to `docs/Phase 0/API_FEASIBILITY.md`. Save the proposed experiment matrix to `docs/Phase 0/EXPERIMENT_PLAN.md`. Update phase notes and project status with the next action. Do not mark the phase complete.

## Constraints
No paid API calls, image generation, uploading reference photos, credential disclosure, dependency installation or production code in this step. Do not ask for API keys in chat; future secrets belong in local `.env` and must be excluded from version control. No provider is selected until the owner approves the experiment and reviews its evidence.

## Response
Summarize findings, files created, local checks actually performed, assumptions, unknowns, blockers and the proposed next prompt. Distinguish verified documentation from actual runtime experiments. Preserve existing files and report any conflicts.
