# StoryFrame — Master roadmap

## Mission
Build a local, CLI-driven, provider-independent production engine that turns a manuscript and existing audiobook into a synchronized illustrated companion video. Lorelei is the first production: six books, approximately ten hours of narration. Protect the novel publication schedule; optimize human time rather than maximizing output immediately.

## Guiding constraints
- Still images first; no animation or UI required.
- Existing narration is authoritative; timing derives from alignment rather than LLM estimates.
- Plan before spending; paid work requires explicit authorization and budget limits.
- Preserve canon, approved asset revisions, source files and all generation attempts.
- Every stage is resumable, independently testable and manually interceptable.
- Provider choices are provisional until demonstrated through API experiments.
- First end-to-end target: approximately five minutes, not an entire book.

## Phases

| Phase | Objective | Gate |
|---|---|---|
| 0 | [API feasibility and visual experiments](Phase%200/PLAN.md) | D |
| 1 | [Project foundation](Phase%201/PLAN.md) | N |
| 2 | [Manuscript import and audio alignment](Phase%202/PLAN.md) | N |
| 3 | [Visual asset registry](Phase%203/PLAN.md) | D |
| 4 | [AI director and cinematographer](Phase%204/PLAN.md) | D |
| 5 | [Production worker and revisions](Phase%205/PLAN.md) | N |
| 6 | [Video renderer and end-to-end pilot](Phase%206/PLAN.md) | N |
| 7 | [Quality control and production efficiency](Phase%207/PLAN.md) | N |
| 8 | [Full Lorelei production](Phase%208/PLAN.md) | N |

## Milestones
- Phase 0: provider feasibility and go/no-go.
- Phases 1–5: reliable production pipeline components.
- Phase 6: five-minute end-to-end pilot and economic review.
- Phase 7: review efficiency before scaling.
- Phase 8: optional full production, subject to publication priorities and budget.

## Collaboration protocol
1. Read PROJECT_STATUS.md, ROADMAP.md, ARCHITECTURE.md, DECISIONS.md and the active PLAN.md.
2. Save each scoped implementation prompt before executing it. Use two-digit sequential numbers within a phase.
3. Save Junie's response verbatim in the matching response file; separately record actual user tests in NOTES.md.
4. Update architecture and decisions when implementation changes them; update PROJECT_STATUS.md after each step.
5. Close a phase only with COMPLETION.md containing evidence, deviations, unresolved issues and approval.
6. Keep future phase plans provisional. Change them when evidence warrants it; record significant decisions rather than rewriting history.

See `0 - concept.md` for original vision; preserve it unchanged. `PROJECT_STATUS.md` is the current handoff, not a duplicate roadmap.
