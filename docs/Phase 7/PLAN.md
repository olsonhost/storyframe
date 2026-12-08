# Phase 7 — Quality control and production efficiency

Status: Planned

## Objective
Reduce human review burden without giving AI unchecked spending authority.

## Dependencies
Phases 5–6

## Work packages
- Generate numbered contact sheets and review reports.
- Evaluate images against shot, reference and continuity constraints using a multimodal model; treat scores as advisory.
- Calibrate against human-reviewed samples and identify false positives/negatives.
- Support approval, flags, suggested prompt revisions and optional bounded retries under explicit budget.
- Add deliberate image reuse, searchable metadata and production status reporting.

## Deliverables
- Contact sheets, inspection reports, review commands and calibrated policy

## Acceptance criteria
- Human reviewer can locate and revise exceptions quickly
- Automated retries are bounded and accounted for
- Review decisions and reuse are auditable; no unapproved output silently enters final render

## Out of scope
No claim of perfect automatic identity or continuity verification.

## Execution
Define numbered Junie prompts as this phase begins. Record responses, actual test evidence and deviations in this directory. Do not advance until the acceptance criteria are verified or explicitly waived in COMPLETION.md.
