# Phase 0 — API feasibility and Infrastructure Setup

Status: In Progress

## Objective
Establish that reference-driven image generation is practical and initialize the core database infrastructure.

## Dependencies
None

## Work packages
1. Inventory official API documentation for Fliki, OpenAI, Gemini and optionally local ComfyUI. (Completed)
2. Initialize StoryFrame database schema on DigitalOcean managed MySQL. (Completed)
3. Implement reusable source material importer and register Lorelei project. (Completed)
4. Build reusable image generation framework and Gemini adapter. (Completed)
5. Execute controlled visual experiments for character/asset consistency. (In Progress - Framework Ready)
6. Review results and select primary provider. (Pending)

## Deliverables
- Provider capability matrix with official source URLs (docs/Phase 0/API_FEASIBILITY.md)
- Database schema implementation and documentation (docs/DATABASE_SCHEMA.md)
- Reusable experiment framework and Gemini provider (src/storyframe/providers/gemini.py)
- Sample outputs (pending live run) and usage report (usage_ledger)
- Provider recommendation and documented fallback

## Acceptance criteria
- At least one provider demonstrates acceptable single- and multi-character consistency in human review
- Database schema for all 12 core tables is initialized and verified
- Actual or explicitly estimated costs recorded; no unauthorized paid calls
- Provider choice or explicit stop/go decision recorded

## Out of scope
Do not build full director or batch-generate the novel during Phase 0.

## Execution
1. **Prompt 01: API Research** - Completed 2026-12-08.
2. **Prompt 02: Database Initialization** - Completed 2026-12-09.
3. **Prompt 03: Source Material Import** - Completed 2026-12-10.
4. **Prompt 04: Experimental Probes** - Completed 2026-12-11 (Implementation).
