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

| D008 | 2026-12-09 | Approved | Use DigitalOcean managed MySQL database instead of SQLite | Scalability and leverage existing infrastructure | D001 (partial) |
| D009 | 2026-12-09 | Approved | Single database environment without separate dev/prod | Simplified initial development for Phase 0/1 | |
| D010 | 2026-12-09 | Approved | Use PHP for database initialization utilities | Leveraging existing reference scripts from AtomicFlix | |
| D011 | 2026-12-09 | Approved | Initial schema consists of twelve tables | Comprehensive coverage for projects, books, assets, jobs, and accounting | |
| D012 | 2026-12-09 | Approved | Database initialization moved from Phase 1 to Phase 0 | Essential prerequisite for asset and job tracking | |
| D013 | 2026-12-09 | Approved | CLI-driven application architecture | Efficiency and automation focus | D001 |
| D014 | 2026-12-09 | Approved | Reference scripts are not dependencies | AtomicFlix code is for reference only | |
| D015 | 2026-12-10 | Approved | Source Import moved from Phase 2 to Phase 0 | Essential for production inventory and planning | |
| D016 | 2026-12-10 | Approved | Python as primary language for project logic | Reusability, library support (PyYAML, mysql-connector) | |
| D017 | 2026-12-10 | Approved | Deterministic whitespace-based word count | Consistent metrics across manuscripts | |
| D018 | 2026-12-11 | Approved | Use Google Gemini as initial image generation provider | Multimodal capabilities, competitive pricing, official Python SDK | D002 |
| D019 | 2026-12-11 | Approved | Use `google-genai` Python SDK for Gemini integration | Official and documented SDK for Gemini models | |
| D020 | 2026-12-11 | Approved | Use Decimal for monetary and cost calculations | Precision and compliance with accounting requirements | |

For significant changes append an entry with date, status, context, alternatives, rationale, consequences and superseded decision ID if applicable. Do not silently replace historical decisions.
