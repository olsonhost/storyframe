# Phase 2 — Manuscript import and audio alignment

Status: Planned

## Objective
Create reliable narration timing tied to source text.

## Dependencies
Phase 1

## Work packages
- Import six manuscript/audio pairs with stable IDs, checksums and ordering. Preserve original files.
- Normalize only non-narrated markup; retain source-offset mapping and report mismatches.
- Probe ElevenLabs forced alignment limits; split long recordings safely when required and stitch offsets.
- Store word or token timing in integer milliseconds, alignment confidence and source provenance.
- Validate monotonicity, missing text, audio duration and boundaries; produce readable alignment diagnostics.

## Deliverables
- Versioned import manifests, normalized text, aligned tokens and diagnostics
- Commands to import, align and validate a selected book

## Acceptance criteria
- Representative passages match audible narration on manual spot checks
- Full selected book timeline has validated timing and discrepancies are reported
- Reruns reuse unchanged results and changed input invalidates dependent data explicitly

## Out of scope
No arbitrary estimated narration timings or source audio regeneration.

## Execution
Define numbered Junie prompts as this phase begins. Record responses, actual test evidence and deviations in this directory. Do not advance until the acceptance criteria are verified or explicitly waived in COMPLETION.md.
