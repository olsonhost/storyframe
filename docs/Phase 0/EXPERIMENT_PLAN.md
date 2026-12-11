# Experiment Plan: Visual Consistency — StoryFrame Phase 0

**Status:** Implementation Complete / Live Verification Pending
**Owner:** Junie / User
**Objective:** Evaluate character and asset consistency across independent generation requests using primary API candidates.

## 0. Implementation Status

The reusable image-generation experiment framework has been implemented.
- **Initial Provider:** Google Gemini (`gemini-3.1-flash-image`, `gemini-3-pro-image`).
- **Framework:** Provider-independent abstraction with YAML-based experiment definitions.
- **Validation:** Offline validation, cost estimation, and reference image verification.
- **Storage:** Local output storage with database tracking in `jobs`, `job_attempts`, `images`, and `usage_ledger`.

## 1. Scope and Subjects

The experiment involves the following established visual assets:

- **Characters:**
  - **Lorelei:** Patrol outfit vs. Civilian attire.
  - **Blackrush:** Standard uniform.
  - **Ebony:** Standard attire.
- **Vehicles:**
  - **The Javelin:** Black muscle car (1987 era).
- **Locations:**
  - **Gamora Building Lobby:** High-tech, slightly brutalist 1980s aesthetic.

## 2. Experiment Matrix

We will generate a series of images (approx. 20–30) covering the following test cases:

| ID | Category | Description | Primary Goal |
| :--- | :--- | :--- | :--- |
| T01 | Single Character | Lorelei portrait (Front, Side, 3/4) | Baseline identity |
| T02 | Multi-Character | Lorelei and Blackrush in conversation | Identity preservation in group |
| T03 | Multi-Character | Lorelei, Blackrush, and Ebony together | Multi-subject scaling |
| T04 | Costume Variant | Lorelei in civilian 80s streetwear | Identity vs. Attire separation |
| T05 | Camera Angles | Low angle "hero" shot vs. Bird's eye view | Perspective stability |
| T06 | Lighting | Neon/Night vs. Harsh fluorescent | Tone consistency |
| T07 | Asset Interaction | Lorelei sitting on the hood of the Javelin | Subject-Prop interaction |
| T08 | Narrative Repetition| The Javelin at Gamora Lobby (3 attempts) | Environmental repeatability |

## 3. Execution & Costs

- **Providers:** Google Gemini 3 (Primary), ComfyUI (Secondary/Comparison).
- **Initial Batch:** 10 images (T01, T02, T07, T08).
- **Expansion:** Proceed to full 30 images only if Initial Batch scores > 3.5 average.
- **Estimated Cost Range:** $0.04 – $0.20 per image (Google Cloud Vertex AI).
- **Total Estimated Budget:** $2.00 – $6.00 for initial experiment.

## 4. Evaluation Rubric (1–5)

1. **Identity (ID):** Does the character look like the reference? (1: Unrecognizable, 5: Identical).
2. **Composition (CP):** Does the layout match the prompt/cinematography?
3. **Narrative Relevance (NR):** Does it depict the specified action/interaction?
4. **Technical Quality (TQ):** Anatomical correctness, resolution, absence of artifacts.

## 5. Stopping Rules

- **Budget Cap:** Immediate stop if total experiment cost reaches $10.00 without user re-authorization.
- **Quality Failure:** Stop if 3 consecutive generations fail to maintain > 50% identity resemblance (score < 2).
- **Credential Error:** Stop if environment-provided secrets fail or leak in logs.

## 6. Next Steps

1. User approves the experiment and provides reference images in `projects/lorelei/assets/`.
2. Junie creates disposable CLI probe scripts to execute requests.
3. Perform the "Initial Batch" and record results in `docs/Phase 0/NOTES.md`.
