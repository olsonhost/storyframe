# Phase 4 — AI director and cinematographer

Status: Planned

## Objective
Transform the book into an auditable timed storyboard.

## Dependencies
Phases 2–3

## Work packages
- Read the complete novel in structured passes; build a canon/continuity bible and scene summaries with source anchors.
- Plan scenes and shots in bounded context windows; carry continuity state forward and avoid spoilers in illustrations.
- Use stable aligned text IDs for boundaries; compute times in code and validate full timeline coverage.
- Favor 10–30 seconds per shot, allow meaningful shorter/longer holds, reaction shots and reusable images. Respect special-place cutaways.
- Produce structured shot definitions, asset bindings, generated prompts and editable overrides. Version model, prompt template and inputs.

## Deliverables
- Book analysis, scene plans, shot timeline, prompt compiler and validation report
- Dry-run planning and editable shot export

## Acceptance criteria
- Five-minute selection has continuous coverage without overlaps or gaps
- Prompts use approved asset IDs and continuity rules; unknown assets are reported
- No image requests occur during planning; rerun does not overwrite manual overrides

## Out of scope
Do not enqueue the whole book automatically.

## Execution
Define numbered Junie prompts as this phase begins. Record responses, actual test evidence and deviations in this directory. Do not advance until the acceptance criteria are verified or explicitly waived in COMPLETION.md.
