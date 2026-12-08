# Phase 6 — Video renderer and end-to-end pilot

Status: Planned

## Objective
Produce the first five-minute illustrated audiobook segment.

## Dependencies
Phases 2, 4–5

## Work packages
- Build FFmpeg timeline manifest from active approved images and exact audio offsets.
- Normalize images to configurable 16:9 output without unintended stretching; use stills and hard cuts initially.
- Render previews with explicit placeholders; final mode rejects missing/unapproved images.
- Use original narration as source; avoid unnecessary re-encoding where container permits, otherwise document audio encoding.
- Validate duration, frame-boundary rounding, audio/video sync and chapter/full-book rendering; assemble five-minute pilot.

## Deliverables
- MP4 renderer, preview mode, validation report and pilot MP4

## Acceptance criteria
- Pilot duration and audio sync match selected narration within frame-rounding tolerance
- A revised image can be included by rerendering without regenerating other images
- Human review confirms pacing, visual consistency and acceptable effort/cost

## Out of scope
No animation, music mixing or publication automation.

## Execution
Define numbered Junie prompts as this phase begins. Record responses, actual test evidence and deviations in this directory. Do not advance until the acceptance criteria are verified or explicitly waived in COMPLETION.md.
