**# StoryFrame — Phase 0, Prompt 04
## Reusable Image Generation Experiments

**Date:** December 11, 2026

### 1. Project context

We are continuing the initial development of StoryFrame, an automated illustrated audiobook production engine.

Phase 0, Prompts 02 and 03 have been successfully completed.

StoryFrame currently has:

- A DigitalOcean managed MySQL database named `storyframe`.
- Twelve initialized relational database tables.
- Secure TLS database connectivity in PHP and Python.
- A functioning Python CLI application.
- YAML project manifests.
- Source material inspection and SHA-256 checksum verification.
- Six registered Lorelei manuscripts and audiobook recordings.
- Approximately 86,473 manuscript words.
- Approximately 9 hours and 35 minutes of narrated audio.
- Successful source import and idempotency tests.

The project owner has also created `scripts/update_book_copies.ps1` to synchronize the source files from the neighboring AtomicFlix project.

Do not modify that script during this task.

Before beginning, review:

- `docs/0 - concept.md`
- `docs/ROADMAP.md`
- `docs/ARCHITECTURE.md`
- `docs/DATABASE_SCHEMA.md`
- `docs/SOURCE_IMPORT.md`
- `docs/DECISIONS.md`
- `docs/PROJECT_STATUS.md`
- `docs/Phase 0/PLAN.md`
- `docs/Phase 0/API_FEASIBILITY.md`, if available
- `docs/Phase 0/EXPERIMENT_PLAN.md`, if available
- `docs/Phase 0/Prompt 03 - Response.md`

Inspect the existing Python package and database schema before implementing new functionality.

### 2. Objective

Implement a small, reusable image-generation experiment framework.

The framework must allow the project owner to:

1. Define an experiment using a YAML file.
2. Supply zero, one or multiple local reference images.
3. Supply a text prompt.
4. Specify a provider and model.
5. Specify supported generation parameters.
6. Validate the experiment without performing a paid API request.
7. Estimate generation costs.
8. Explicitly authorize and execute an individual generation request.
9. Retrieve and save generated images locally.
10. Record the job and generation attempt in MySQL.
11. Record available usage and expenditure information.
12. Repeat the experiment without destroying previous results.

This is an experimental framework, not the complete StoryFrame production engine.

The implementation should establish reusable infrastructure that can eventually be incorporated into the production worker.

### 3. Initial provider selection

Implement Google Gemini image generation as the first provider.

Use Google's official Python Gen AI SDK (`google-genai`) where practical.

Review the current official documentation:

- https://ai.google.dev/gemini-api/docs/image-generation
- https://ai.google.dev/gemini-api/docs/pricing/
- https://ai.google.dev/gemini-api/docs/models

Potential models include:

- `gemini-3-pro-image`
- `gemini-3.1-flash-image`
- `gemini-3.1-flash-lite-image`
- `gemini-nano-banana-2.1`
- `gemini-nano-banana-3`

These model identifiers must be verified against current documentation and actual account availability.

Do not assume that all models support identical request parameters, reference-image limits, resolutions or response structures.

Select a documented, suitable model for the initial reference-image experiment.

The model must be configurable, not hardcoded throughout the application.

Use the documented Interactions API or generateContent API as appropriate for the selected model and installed SDK.

Prefer one supported API approach initially rather than implementing multiple Google API variants unnecessarily.

Document the selected API method and the reasons for the selection.

If the Python SDK is incompatible with the existing Python version, report the incompatibility and propose a minimal solution. Do not silently replace the project owner's Python environment.

### 4. Credentials and configuration

Use the project-root `.env` file.

The proposed environment variables are:

- `GEMINI_API_KEY`
- `GEMINI_API_KEY_NAME`

The API key name is an optional human-readable StoryFrame account alias for usage reporting.

Do not expose API credentials in:

- Terminal output.
- Database records.
- Log files.
- Request or response artifacts.
- Exception messages.
- Documentation.
- Experiment YAML files.

Do not modify the existing `.env` file without authorization.

If credentials are missing, implement and test all non-network functionality and report the missing prerequisite.

Do not access unrelated AtomicFlix services or credentials.

Reuse the existing secure StoryFrame database connection module.

### 5. Provider-independent architecture

Create a small provider abstraction within the existing `src/storyframe/` package.

Suggested organization:

- `src/storyframe/providers/`
- `src/storyframe/providers/base.py`
- `src/storyframe/providers/gemini.py`
- `src/storyframe/providers/registry.py`
- `src/storyframe/experiments/`
- `src/storyframe/accounting/`

Adapt the structure to the existing repository conventions.

The provider abstraction should define common request and result objects containing information such as:

#### Generation request

- Provider name.
- Model identifier.
- Prompt.
- Ordered collection of reference images.
- Reference labels or descriptions.
- Generation parameters.
- Request correlation identifier.
- Timeout settings.

#### Generation result

- Provider name.
- Requested model.
- Actual model identifier or version, where returned.
- Provider request or interaction identifier.
- Generated image data.
- Image MIME types.
- Provider response metadata.
- Usage information.
- Completion status.
- Error information.
- Request duration.

Keep provider-specific SDK response objects inside the provider implementation.

The experiment runner should consume the common StoryFrame result object.

Do not implement OpenAI, Fliki or ComfyUI adapters today.

Do not create unnecessary abstraction layers or a complex plugin framework.

### 6. Experiment definitions

Support human-editable YAML experiment definitions.

Use the following project-relative directory conventions:

- `assets/references/`
- `projects/{project}/experiments/definitions/`
- `projects/{project}/experiments/results/`

Create these directories where necessary.

An experiment definition should support:

- Experiment schema version.
- Project slug.
- Experiment slug.
- Human-readable name.
- Description.
- Provider.
- Model.
- Ordered reference-image list.
- Reference labels.
- Prompt.
- Supported generation parameters.
- Optional provider-specific parameters.
- Maximum request count.
- Maximum estimated expenditure.

Reference image paths must be relative to the project directory.

Support zero, one or multiple reference images, subject to the selected model's capabilities.

Example:

```yaml
experiment_version: 1
project: lorelei
slug: 001-lorelei-portrait
name: Lorelei Character Identity Test

description: >
  Evaluate character identity preservation
  using reference photographs.

provider: gemini
model: gemini-3-pro-image

references:
  - path: assets/references/lorelei/portrait.jpg
    label: Lorelei facial identity

  - path: assets/references/lorelei/profile.jpg
    label: Lorelei side profile

prompt: |
  Create a cinematic character portrait of Lorelei
  using the supplied reference photographs.

  Preserve her facial identity and distinguishing
  characteristics.

  She is standing on a city rooftop at night
  in 1987, with neon city lights behind her.

  Produce a single widescreen cinematic still.
  No text, borders or collage.

parameters:
  aspect_ratio: "16:9"
  image_size: "1K"

budget:
  max_requests: 1
  max_estimated_cost_usd: 0.50
```

The parameters above describe our desired common interface. Translate them into the selected provider's actual documented request parameters.

Reject unsupported parameters clearly instead of silently ignoring them.

Do not assume that arbitrary seed values, negative prompts, image counts or other controls are supported by every image-generation model.

### 7. Experiment validation

Before performing an API request:

- Validate the experiment schema version.
- Confirm that the project exists in the database.
- Validate the experiment slug.
- Validate the provider and model configuration.
- Confirm that the prompt is nonempty.
- Validate supported generation parameters.
- Validate the reference-image count.
- Resolve reference-image paths safely.
- Prevent paths from escaping the intended project directory.
- Confirm that reference files exist and are readable.
- Validate image contents and MIME types.
- Inspect image dimensions.
- Validate applicable file-size and request-size limitations.
- Calculate SHA-256 checksums for reference files.
- Validate the configured request and budget limits.
- Confirm that the required credentials are available before live execution.

Use Pillow or another appropriate lightweight library for image inspection.

Reference labels should be incorporated into the actual generation request in a meaningful and documented manner, rather than being retained only as unused YAML metadata.

Do not modify the original reference photographs.

Do not silently omit invalid reference images.

Use clear, actionable error messages.

### 8. Reference snapshots and reproducibility

Each executed attempt must preserve enough information to understand exactly what was submitted.

Record:

- The original experiment definition.
- The effective submitted prompt.
- The model identifier.
- Generation parameters.
- Ordered reference-image paths.
- Reference labels.
- Reference SHA-256 checksums.
- Image dimensions and MIME types.
- Relevant SDK and API version information.

Where practical, preserve the exact submitted reference-image bytes in an immutable attempt snapshot, or reference an existing immutable file with the same verified checksum.

Do not duplicate large reference files unnecessarily if a safe content-addressed approach is straightforward.

Do not introduce a complex asset storage system for this initial experiment.

If any reference changes between validation and request execution, detect the change and refuse execution or repeat validation.

Do not store base64-encoded image content in MySQL.

### 9. Database integration

Use the existing database schema.

Inspect the actual definitions of:

- `jobs`
- `job_attempts`
- `images`
- `usage_ledger`

Use their existing columns, status conventions, constraints and relationships.

Do not introduce schema changes unless an essential incompatibility is identified.

If changes are necessary, report the incompatibility and propose a separate migration.

#### Job lifecycle

Before submitting a live generation request:

- Create a job associated with the Lorelei project.
- Identify it as an experimental image-generation job using the existing job-type conventions.
- Record the provider, model and experiment definition.
- Record the estimated cost.
- Record the explicit execution authorization.
- Transition the job to processing.
- Create a corresponding job attempt.
- Commit these records before making the external API request.

Do not hold a database transaction open while waiting for the image-generation provider.

The existing job status convention is:

- 0 = Created
- 1 = Queued
- 2 = Done
- 3 = Processing
- 4 = Paused
- 5 = Cancelled
- 9 = Error

Use the actual documented implementation if it differs.

The experiment runner may execute its newly authorized job directly.

Do not implement polling or general-purpose worker execution during this task.

#### Job attempt

Record available information including:

- Job ID.
- Attempt number.
- Provider and model.
- Submitted prompt.
- Reference snapshot.
- Sanitized request metadata.
- Sanitized response metadata.
- External request or interaction identifier.
- HTTP status, where available.
- Start and completion timestamps.
- Request duration.
- Errors and failure classifications.

Preserve unsuccessful attempts.

#### Images

Create an image record for each successfully retrieved image.

Record:

- Project ID.
- Originating job attempt ID.
- Local file path.
- MIME type.
- Actual image dimensions.
- File size.
- SHA-256 checksum.
- Provider.
- Model.
- Prompt.
- Generation parameters.
- Relevant metadata.

Generated experimental images must initially be unreviewed.

A technically successful image generation must not imply creative approval.

Do not create placeholder scene, shot or alignment records.

Experimental jobs do not need to be associated with a book or shot.

### 10. Local output storage

Store results in uniquely identified directories.

Suggested structure:

```text
projects/{project}/experiments/results/
  001-lorelei-portrait/
    job-000001/
      attempt-001/
        experiment.yaml
        request.json
        response.json
        usage.json
        result.json
        image-001.png
```

Adapt file naming and metadata formats as appropriate.

Requirements:

- Preserve all previous results.
- Never silently overwrite an existing generated image.
- Use the actual MIME type to determine the appropriate file extension.
- Validate that returned bytes represent a readable image.
- Calculate the file checksum.
- Prefer atomic file writes.
- Preserve sanitized response metadata separately from image data.
- Store project-relative paths in the database.
- Ensure output directories cannot escape the project directory.

If the provider returns more than one final image, preserve the returned images and accurately record the result rather than silently discarding potentially billed outputs.

Do not mistake intermediate reasoning or thought images for final output images.

Do not upload anything to DigitalOcean Spaces or CDN storage.

### 11. Pricing and usage accounting

Create a small provider pricing configuration.

Suggested path:

`config/pricing/gemini.yaml`

The configuration should support:

- Model identifier.
- Pricing effective date or verification date.
- Official pricing source URL.
- Input text or image token rates.
- Output text token rates.
- Reasoning token rates, where applicable.
- Output image token rates or per-image rates.
- Resolution-dependent pricing.
- Currency.
- Service tier.

Only implement pricing rules relevant to the initial selected model or models.

Do not attempt to implement Google's entire pricing catalog.

Use Decimal arithmetic for monetary calculations.

Keep provider pricing outside the Python source code.

Before execution, calculate and display a conservative estimated request cost.

Compare the estimate against the experiment's configured budget.

Reject live execution if required pricing information is unavailable or the estimate exceeds the authorized amount.

Be explicit that a local cost estimate is not necessarily an enforceable provider billing ceiling.

Do not claim to guarantee a maximum actual charge unless the provider exposes a mechanism that enforces it.

Use provider-reported usage information when available.

Preserve the raw usage metadata, excluding sensitive information.

Avoid double-counting:

- Image output tokens already included in total output usage.
- Reasoning tokens already included in reported totals.
- Per-image costs and token-based image charges for the same output.
- Estimated and subsequently reconciled charges.

Create appropriate `usage_ledger` records.

Record calculated monetary costs as estimates unless the provider explicitly supplies authoritative actual billed amounts.

Leave unknown actual costs unset rather than representing them as zero.

Record usage for unsuccessful requests when available.

An error or a response containing no final image does not necessarily mean the provider incurred no billable usage.

### 12. Error handling and interrupted requests

Handle at least the following situations:

- Missing API credentials.
- Invalid experiment definition.
- Missing or corrupt reference images.
- Unsupported model or parameters.
- Authentication failure.
- Billing or quota failure.
- Rate limiting.
- Network timeout.
- Provider server failure.
- Blocked or refused generation.
- Successful response containing no usable final image.
- Invalid image data.
- Local filesystem write failure.
- Database failure after provider execution.

Do not automatically retry paid image-generation requests during this initial implementation.

Disable SDK-level automatic retries for generation operations where supported.

A timeout may occur after the provider has accepted and billed the request.

For ambiguous request outcomes:

- Preserve the attempt record.
- Record the uncertain execution or billing state.
- Retain any known provider request identifier.
- Require explicit user intervention before another paid request.

If an image is received but database persistence fails, preserve the downloaded image and associated local result metadata so it can be reconciled later without another generation request.

Do not invent provider idempotency capabilities.

Do not automatically resubmit interrupted jobs.

### 13. Extend the StoryFrame CLI

Integrate the new commands into the existing CLI.

Preferred commands:

```powershell
python -m storyframe experiment validate lorelei 001-lorelei-portrait

python -m storyframe experiment run lorelei 001-lorelei-portrait --dry-run

python -m storyframe experiment run lorelei 001-lorelei-portrait --execute

python -m storyframe experiment list lorelei

python -m storyframe experiment show 1

python -m storyframe usage lorelei
```

Preserve the existing import and status commands.

#### Validate

Perform local experiment validation and display relevant configuration.

No paid API calls.

No database modifications.

#### Dry run

Validate inputs, inspect references, display the effective prompt, generation parameters and cost estimate.

Display the database operations that would occur.

Do not submit a generation request.

Do not create production database records.

#### Execute

Require the explicit `--execute` option.

Display the requested provider, model, reference count and estimated expenditure.

Perform no more than one generation request per invocation during this initial implementation.

Reject incompatible request-count settings rather than silently executing a batch.

The CLI must not perform paid generation by default.

#### List

Display previous experimental jobs and their current status.

Include experiment name, provider, model, execution date, result count and estimated cost where available.

#### Show

Display the details of a particular experimental job and its attempts.

Include generated image paths, usage information, errors and available metadata.

#### Usage

Display a read-only accounting summary for the project.

Include:

- Provider.
- Model.
- Number of recorded requests.
- Number of successful requests.
- Number of failed or uncertain requests.
- Generated image count.
- Available input and output token totals.
- Estimated costs.
- Confirmed actual costs, where available.
- Outstanding unreconciled usage.

Clearly distinguish estimated and confirmed expenditure.

### 14. Initial Lorelei experiment

Create an experiment definition for the first character identity test:

`projects/lorelei/experiments/definitions/001-lorelei-portrait.yaml`

Inspect the following directory for user-supplied reference photographs:

`projects/lorelei/assets/references/lorelei/`

Use actual filenames where available.

If the photographs have not yet been supplied, create an illustrative experiment template and clearly report which reference paths must be populated.

Do not download substitute photographs from the internet.

Do not search the neighboring AtomicFlix project for personal photographs.

Use only images deliberately supplied by the project owner for this experiment.

The initial prompt should request:

- A cinematic character portrait of Lorelei.
- Facial identity preservation.
- Preservation of distinguishing characteristics.
- A confident or mischievous expression.
- A city rooftop at night in 1987.
- Neon urban lighting.
- Realistic cinematic photography.
- A single widescreen still image.
- No captions, text or collage.

Use a modest output resolution, preferably 1K where supported.

The desired aspect ratio is 16:9.

Do not mark the generated image as approved automatically.

Additional experiment templates may be created for:

- Full-body environmental composition.
- Cowboy Lorelei costume variation.
- Blackrush and Lorelei together.
- Characters interacting with the Javelin.

Do not execute these additional experiments during this task.

### 15. Testing

Implement automated tests using mocked provider responses.

Tests should cover:

- Experiment YAML parsing.
- Invalid configuration.
- Missing reference images.
- Corrupt reference images.
- Reference-image ordering and checksums.
- Path traversal protection.
- Unsupported generation parameters.
- Cost estimation.
- Budget rejection.
- Dry-run behavior.
- Successful mocked generation.
- Multiple returned final images.
- Responses containing no usable image.
- Provider refusal.
- Authentication failure.
- Ambiguous timeout.
- Failure without automatic retry.
- Image output persistence.
- Unique output paths.
- Credential redaction.
- Database accounting behavior.
- Preservation of previous results.

Use temporary directories and isolated test data.

Do not populate the production Lorelei project with fabricated successful generation records.

Do not execute paid API requests as part of the automated test suite.

Run the existing source import tests to confirm that the new functionality has not introduced regressions.

### 16. Live experiment authorization

This implementation task does not itself authorize Junie to execute paid image-generation requests.

Complete the implementation, automated tests and dry run first.

Provide the project owner with the exact command necessary to execute the first live experiment.

The project owner will independently run the command containing `--execute` when the reference photographs and API credentials are ready.

The initial experiment definition should specify:

- Maximum requests: 1.
- Maximum estimated expenditure: USD 0.50.

Do not increase these limits automatically.

Do not execute additional requests if the first result is unsuccessful.

Document how the project owner can inspect the resulting image and the corresponding database records.

### 17. Documentation

Create:

`docs/IMAGE_GENERATION.md`

Document:

- Provider-independent architecture.
- Gemini integration.
- Verified SDK and API method.
- Supported model identifiers.
- Supported parameters.
- Environment configuration.
- Reference-image directory conventions.
- Experiment YAML format.
- CLI commands.
- Output directory structure.
- Database integration.
- Usage and cost estimation.
- Explicit execution authorization.
- Failure and retry handling.
- Known limitations.
- Instructions for running the first live experiment.

Create or update:

`docs/Phase 0/EXPERIMENT_PLAN.md`

Describe the planned character identity, costume variation, multi-character and prop consistency experiments.

Include proposed evaluation criteria.

Update:

- `docs/ARCHITECTURE.md`
- `docs/DECISIONS.md`
- `docs/PROJECT_STATUS.md`
- `docs/Phase 0/PLAN.md`
- `docs/Phase 0/NOTES.md`

Record that Gemini is our initial experimental provider, not a permanent provider commitment.

Do not modify `docs/0 - concept.md`.

Ensure that generated images, private reference photographs, credential files and sensitive response artifacts are appropriately excluded from version control.

Retain shareable experiment definitions and documentation.

### 18. Scope restrictions

Do not implement:

- The complete production worker.
- Automatic job polling.
- Automatic paid retries.
- Batch generation.
- Character asset management.
- Persistent provider character profiles.
- Manuscript analysis.
- Audio alignment.
- Scene or shot planning.
- Automated image quality evaluation.
- Video rendering.
- CDN uploads.
- A web interface.
- Additional image-generation provider adapters.

Do not modify the neighboring AtomicFlix project.

Do not modify existing source manuscripts or audiobook recordings.

Avoid overengineering.

Today's objective is a small, reliable and reusable vertical slice through the generation infrastructure.

### 19. Acceptance criteria

The implementation portion of this task is complete when:

- A valid experiment definition can be loaded.
- Reference images can be validated and inspected.
- The provider and model can be configured.
- Supported generation parameters are validated.
- The Gemini adapter is implemented using a documented API.
- The provider interface is reusable.
- Dry-run mode works without API requests or database writes.
- Live execution requires explicit authorization.
- A single generation request can be initiated.
- Returned image data can be saved locally.
- Generation attempts can be recorded.
- Image records can be created.
- Usage can be recorded.
- Cost estimates are calculated and identified correctly.
- Previous results are preserved.
- Error handling does not automatically cause duplicate paid requests.
- Mocked tests pass.
- Existing source import tests continue to pass.
- Documentation is updated.

Final live-provider acceptance remains pending until the project owner executes the first actual experiment.

Do not claim live API verification or successful character generation based solely on mocked tests.

### 20. Completion response

Provide a detailed completion report containing:

- Files created.
- Files modified.
- Dependencies added.
- SDK version and Python compatibility.
- Provider API method selected.
- Verified model identifiers.
- Supported generation parameters.
- CLI commands.
- Pricing assumptions and source URLs.
- Database integration details.
- Output storage conventions.
- Automated test results.
- Dry-run results.
- Reference photographs discovered, if any.
- Credential availability, without exposing credentials.
- Known limitations.
- Deviations from this prompt.
- Outstanding issues.
- Exact command to execute the first live experiment.
- Recommended next development step.

Save the response as:

`docs/Phase 0/Prompt 04 - Response.md`

Update `docs/PROJECT_STATUS.md` to accurately distinguish implementation completion from pending live API verification.

Stop after completing this task.


## Addendum — Reference Image Collection and Character Identity

The project owner has already populated the Lorelei reference image directory and the experiment definition:

`projects/lorelei/experiments/definitions/001-lorelei-portrait.yaml`

The experiment currently contains twelve reference entries, consisting of actual photographs of the actress Victoria and previously generated renderings of her portraying Lorelei.

Preserve the existing user-authored experiment definition. Do not overwrite it with the illustrative template from the original prompt.

### Additional requirements

1. Do not impose an arbitrary limit of four reference images. Determine the actual documented reference-image count and request-size limitations for the selected model.

2. Distinguish the maximum accepted input image count from the provider's recommendations for high-fidelity character consistency.

3. Preserve the ordering and individual labels of all reference images when constructing the API request.

4. Detect duplicate reference paths and duplicate file checksums. Report them during validation. Do not silently remove references or substitute other files.

5. The project owner intends the actual photographs of Victoria to be authoritative identity references. Previously generated superhero renderings provide supplementary costume and character design information.

6. Do not silently resize, crop, compress or otherwise modify reference photographs. If preprocessing is necessary to meet provider limitations, document the proposed transformation and preserve the originals.

7. Report the total number of reference images, individual dimensions, MIME types, file sizes, combined request payload estimate and estimated input image cost during dry-run execution.

8. Support experimentation using different subsets of the same reference-image collection without requiring source-code changes.

9. Character identity preservation is a particularly important evaluation criterion for Lorelei. We are interested in determining whether increasing the number of reference images improves or degrades the generated likeness.

10. Do not perform any paid API calls. The project owner will execute the initial experiments independently.

The future visual asset registry may distinguish actors, fictional characters, character variants and reference-image roles. Do not implement that additional architecture during this task.**