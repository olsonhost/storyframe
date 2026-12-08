# Phase 3 — Visual asset registry

Status: Planned

## Objective
Make character and world references portable and reusable.

## Dependencies
Phases 0–2

## Work packages
- Define stable IDs for characters, variants, locations, vehicles, props and styles.
- Discover candidate assets from the novel; distinguish canon from AI inference and require approval of material design choices.
- Support parent variants, reference paths and immutable asset revisions; resolve inherited attributes deterministically.
- Generate samples via selected provider, retain attempts and approve exact versions.
- Export/import editable YAML; validate paths, hashes and conflicting edits.

## Deliverables
- Asset registry and CLI for discovery, editing, sampling and approval
- Initial approved assets for proof-of-concept passage

## Acceptance criteria
- A variant preserves parent identity while changing approved attributes
- Exact approved references resolve reproducibly for a generation request
- Unapproved assets are flagged before production

## Out of scope
Do not generate every asset in the universe yet.

## Execution
Define numbered Junie prompts as this phase begins. Record responses, actual test evidence and deviations in this directory. Do not advance until the acceptance criteria are verified or explicitly waived in COMPLETION.md.
