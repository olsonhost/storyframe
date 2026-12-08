# StoryFrame — Decision log

Initial entries are proposed baselines from the concept discussion; confirm or amend during implementation.

| ID | Status | Decision | Reason |
|---|---|---|---|
| D001 | Proposed | Standalone local Python CLI with SQLite and FFmpeg | Minimize infrastructure and manual work |
| D002 | Proposed | Provider-agnostic image generation; local canonical asset registry | Avoid vendor lock-in and unverified Fliki features |
| D003 | Proposed | Align existing narration, calculate timings in code | Accurate synchronization without regenerating audio |
| D004 | Proposed | Immutable attempts and separately approved image versions | Safe regeneration, rollback and reproducibility |
| D005 | Proposed | Explicit paid-job authorization and usage ledger | Spread production across budget cycles |
| D006 | Proposed | Five-minute pilot before full production | Validate quality, cost and human effort |
| D007 | Proposed | Separate timeline shots from generated images | Allow deliberate reuse |

For significant changes append an entry with date, status, context, alternatives, rationale, consequences and superseded decision ID if applicable. Do not silently replace historical decisions.
