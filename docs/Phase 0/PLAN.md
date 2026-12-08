# Phase 0 — API feasibility and visual experiments

Status: Planned

## Objective
Establish that reference-driven image generation is practical before committing to a provider.

## Dependencies
None

## Work packages
- Inventory official API documentation for Fliki, OpenAI, Gemini and optionally local ComfyUI; record date, model IDs, capabilities and limitations.
- Build disposable CLI probes for reference-based generation, local downloads, usage reporting and error handling. Keep credentials in environment variables.
- Use approved reference photographs of Lorelei, Blackrush and Ebony, plus the Javelin and one location. Test single-character, multi-character, costume variants, lighting and camera angles.
- Start with a small authorized batch; expand toward 20–30 images only after reviewing cost and early results. Compare repeatability, identity, composition, latency and costs.
- Record whether direct 16:9 output is supported, reference limits, retention/rights terms and whether usage and remote job IDs are available.

## Deliverables
- Provider capability matrix with official source URLs and test evidence
- Reproducible probe scripts, sample outputs and usage report
- Provider recommendation and documented fallback

## Acceptance criteria
- At least one provider demonstrates acceptable single- and multi-character consistency in human review
- Actual or explicitly estimated costs recorded; no unauthorized paid calls
- Provider choice or explicit stop/go decision recorded

## Out of scope
Do not build production database, full director or batch-generate the novel.

## Execution
Define numbered Junie prompts as this phase begins. Record responses, actual test evidence and deviations in this directory. Do not advance until the acceptance criteria are verified or explicitly waived in COMPLETION.md.
