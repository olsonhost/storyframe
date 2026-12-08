# Phase 1 — Project foundation

Status: Planned

## Objective
Build a small durable local CLI and persistence layer.

## Dependencies
Phase 0

## Work packages
- Establish Python environment, packaging, CLI entrypoint, configuration precedence and secret handling.
- Define SQLite migrations, project records, job lifecycle and attempt history; enable foreign keys and transactional claiming.
- Define provider interfaces and capability descriptors without forcing identical features.
- Implement usage ledger with units, estimated/actual distinction, reservations and configurable spending limits.
- Add fake providers, automated tests, logging, workspace initialization and recovery conventions.

## Deliverables
- Installable CLI, migrations, config examples, fake provider and tests
- Architecture and operational setup instructions

## Acceptance criteria
- Fresh initialization is repeatable; existing data survives reruns
- Fake jobs can be claimed and recovered without duplicate local completion
- Budget guard rejects work beyond configured authorization; secrets never logged

## Out of scope
No full image production or UI.

## Execution
Define numbered Junie prompts as this phase begins. Record responses, actual test evidence and deviations in this directory. Do not advance until the acceptance criteria are verified or explicitly waived in COMPLETION.md.
