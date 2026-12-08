# Phase 5 — Production worker and revisions

Status: Planned

## Objective
Generate and revise individual images safely within budget.

## Dependencies
Phases 1, 3–4

## Work packages
- Implement explicit queue authorization; states 0 created, 1 queued, 3 processing, 2 done, 9 error; approval is separate.
- Record immutable attempt manifests, submitted prompts, asset revisions, remote IDs, cost, error and files.
- Handle polling, throttling, bounded retries, cancellation and uncertain remote submissions; reconcile before resubmitting when possible.
- Stage downloads atomically, validate image files, retain old versions and permit restoration.
- Support CLI selection, edits, regenerate, retry, restore and budget-constrained worker runs.

## Deliverables
- Production worker, provider adapter, revision tools and recovery tests

## Acceptance criteria
- A selected paid batch completes within configured authorization
- Failed and interrupted jobs recover safely; uncertain billing is visible
- Regenerating one shot leaves unrelated shots and the previously approved image intact

## Out of scope
No unlimited retries or implicit authorization for paid batches.

## Execution
Define numbered Junie prompts as this phase begins. Record responses, actual test evidence and deviations in this directory. Do not advance until the acceptance criteria are verified or explicitly waived in COMPLETION.md.
