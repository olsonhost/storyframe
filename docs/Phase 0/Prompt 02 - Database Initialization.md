# StoryFrame — Phase 0, Prompt 02
## Database Initialization and Initial Schema

**Date:** December 9, 2026

### 1. Project context

We are continuing the initial development of StoryFrame, an automated illustrated audiobook production engine.

Before beginning, review the following documents where available:

- `docs/0 - concept.md`
- `docs/ROADMAP.md`
- `docs/ARCHITECTURE.md`
- `docs/PROJECT_STATUS.md`
- `docs/DECISIONS.md`
- `docs/NOTES.md`
- `docs/Phase 0/PLAN.md`
- Previous Phase 0 prompts, responses and notes.

Pay particular attention to Section 7, "Database architecture and job management," in the original concept document.

The project owner has completed the following preparation:

- Created the StoryFrame project in IntelliJ IDEA.
- Created the initial project directory structure.
- Created a database named `storyframe` on an existing DigitalOcean managed database server.
- Created a project-root `.env` file containing database connection parameters, DigitalOcean CDN credentials and ElevenLabs API credentials.
- Copied the `/api` and `/scripts` directories from the neighboring AtomicFlix project into StoryFrame for reference.
- Created README files in those directories explaining their origin and purpose.

The `storyframe` database has been created but does not yet contain application tables.

### 2. Architectural change: Managed database instead of SQLite

The original StoryFrame concept proposed using SQLite.

We have elected instead to use the existing DigitalOcean managed relational database infrastructure. Inspect the actual connection implementation and server version to confirm MySQL compatibility before selecting database-specific syntax.

StoryFrame will use a single database named `storyframe`.

Unlike AtomicFlix, StoryFrame will not maintain separate development and production databases.

Do not introduce `dev` or `prod` command-line arguments, environment selectors or separate database configurations.

The database connection environment variables are:

- `DB_HOST`
- `DB_NAME`
- `DB_USER`
- `DB_PASS`
- `DB_CHARSET`
- `DB_PORT`

Use these variables directly.

Do not modify the existing `.env` file or expose its contents, passwords, API keys or other credentials in terminal output or documentation.

Ensure `.env` is excluded from version control.

Record the change from SQLite to the managed database in `docs/DECISIONS.md`, superseding only the relevant portions of the original architectural decision.

### 3. Examine existing reference scripts

Inspect:

- `/api/README.md`
- `/scripts/README.md`
- `/api/v1/db.php`
- `/scripts/migrate.php`

The existing `db.php` script demonstrates how AtomicFlix reads its environment configuration and establishes a database connection.

The existing `migrate.php` script demonstrates how we have historically performed database migrations.

Use these working examples as the basis for StoryFrame's initial database initialization script.

Do not modify or delete the original reference scripts unnecessarily.

If `db.php` contains AtomicFlix-specific assumptions or development/production environment selection, adapt the necessary connection logic into a small StoryFrame-specific connection helper. Preserve the original reference implementation.

Do not introduce dependencies on unrelated AtomicFlix application components.

The other scripts in these directories are available for future reference but are not part of the current task.

### 4. Create the database initialization script

Create:

`scripts/create_storyframe_db.php`

Use the existing `scripts/migrate.php` as the starting point.

Adapt it to connect to the StoryFrame database using the project-root `.env` file.

The script should be executable from the command line:

`php scripts/create_storyframe_db.php`

It should also support:

`php scripts/create_storyframe_db.php --dry-run`

And:

`php scripts/create_storyframe_db.php --verify`

Requirements:

- Resolve project paths reliably, independently of the current working directory.
- Use the existing PDO connection approach where practical.
- Preserve any required TLS settings for DigitalOcean managed database connections.
- Validate that all required connection variables are present.
- Verify that `DB_NAME` is exactly `storyframe`.
- After connecting, verify that the selected database is actually `storyframe`.
- Abort if either database-name check fails.
- Determine the database engine and server version.
- Use InnoDB and utf8mb4 where supported.
- Create tables in the proper dependency order.
- Establish primary keys, foreign keys, unique constraints and appropriate indexes.
- Report the creation or existing status of each table.
- Report errors clearly without exposing credentials.
- Return a nonzero exit code if initialization fails.

The script must be safe to execute more than once.

Use non-destructive table creation operations. Existing data must never be dropped, truncated, replaced or silently altered by this initialization script.

If a table already exists but differs from the expected schema, report the discrepancy rather than assuming that `CREATE TABLE IF NOT EXISTS` has resolved it.

The dry-run mode should display the proposed operations without executing DDL statements.

The verify mode should inspect the existing schema and report missing or incompatible tables, columns, indexes and relationships without modifying anything.

Be aware that MySQL DDL operations can cause implicit commits. Do not claim that all schema creation operations can be rolled back atomically.

### 5. Initial schema design

Create the twelve tables described below.

These are our initial best guesses about the StoryFrame data model. They are not intended to be a permanent or exhaustive schema.

Use professional judgment regarding column types, lengths, nullability, defaults, indexes and foreign-key constraints.

Prefer the following general conventions:

- Consistent snake_case naming.
- Numeric primary keys, preferably BIGINT UNSIGNED where appropriate.
- Human-readable slugs or stable external identifiers where useful.
- UTC timestamps.
- Integer millisecond values for audiobook and video timing.
- LONGTEXT for manuscript excerpts, prompts and potentially large response bodies.
- JSON columns for structured metadata where supported.
- DECIMAL rather than floating-point values for monetary accounting.
- Explicit status values.
- Nullable fields for information that may not yet be available.

Document any material deviations from the proposed schema.

#### 5.1 `projects`

Represents a complete StoryFrame production.

Proposed columns:

- `id`
- `slug`
- `name`
- `description`
- `project_path`
- `language`
- `visual_style`
- `status`
- `config_json`
- `metadata_json`
- `created_at`
- `updated_at`

The project path should support portable relative paths rather than requiring absolute paths specific to one workstation.

The slug must be unique.

Our first production will eventually be `lorelei`, but the system must support additional projects.

#### 5.2 `books`

Represents an individual book, episode or source audiobook within a project.

Proposed columns:

- `id`
- `project_id`
- `slug`
- `sequence_number`
- `title`
- `description`
- `manuscript_path`
- `normalized_manuscript_path`
- `manuscript_checksum`
- `audio_path`
- `audio_checksum`
- `audio_duration_ms`
- `word_count`
- `language`
- `status`
- `metadata_json`
- `created_at`
- `updated_at`

Establish a relationship to `projects`.

The book slug and sequence number should be unique within their respective project.

The checksum fields will eventually help determine whether source files have changed and whether derived alignment and planning data may have become stale.

#### 5.3 `alignments`

Stores the timing information associating narrated words or text segments with the source audiobook.

Proposed columns:

- `id`
- `book_id`
- `alignment_version`
- `sequence_number`
- `text`
- `start_ms`
- `end_ms`
- `character_start`
- `character_end`
- `confidence`
- `provider`
- `model`
- `metadata_json`
- `created_at`

Establish a relationship to `books`.

Support multiple alignment revisions without silently overwriting historical results.

Index the book, alignment version, sequence number and timing fields appropriately.

Confidence must be nullable because not all alignment providers expose comparable confidence measurements.

Character offsets should refer to the normalized manuscript and use a documented indexing convention.

The table should accommodate tens or hundreds of thousands of alignment records without difficulty.

Raw provider alignment responses may also be preserved as files and referenced through the appropriate job attempt records.

#### 5.4 `scenes`

Represents a logical narrative scene identified during manuscript analysis.

A narrative scene is not necessarily an individual illustrated shot. It may contain many shots.

Proposed columns:

- `id`
- `book_id`
- `sequence_number`
- `chapter_identifier`
- `title`
- `summary`
- `source_text`
- `character_start`
- `character_end`
- `start_ms`
- `end_ms`
- `location_description`
- `time_of_day`
- `mood`
- `continuity_json`
- `metadata_json`
- `status`
- `created_at`
- `updated_at`

Establish a relationship to `books`.

Permit scene definitions to exist before audio alignment has been completed.

#### 5.5 `shots`

Represents a single planned image placement on the audiobook timeline.

Proposed columns:

- `id`
- `book_id`
- `scene_id`
- `sequence_number`
- `slug`
- `title`
- `source_text`
- `character_start`
- `character_end`
- `start_ms`
- `end_ms`
- `director_notes`
- `cinematographer_notes`
- `original_prompt`
- `revised_prompt`
- `negative_prompt`
- `prompt_revision`
- `shot_type`
- `camera_angle`
- `lighting`
- `mood`
- `style`
- `continuity_json`
- `generation_settings_json`
- `active_image_id`
- `approval_status`
- `review_notes`
- `metadata_json`
- `created_at`
- `updated_at`

Establish relationships to `books`, `scenes` and the selected image in `images`.

The active image relationship must be nullable.

The original AI-generated prompt and manually revised prompt must be stored separately.

Never overwrite the original prompt merely because the user has revised it.

The revised prompt, when present, becomes the effective prompt used for subsequent generation.

Shot timing is authoritative. Duration may be calculated from `end_ms - start_ms` rather than maintaining an independently editable duration column.

Support images lasting anywhere from a few seconds to several minutes. Do not impose an arbitrary maximum duration.

Multiple shots may reference the same approved image.

#### 5.6 `assets`

Represents reusable visual assets and their variants.

Supported asset categories should initially include:

- Character
- Character variant
- Location
- Vehicle
- Prop
- Costume
- Creature
- Visual style
- Other

Proposed columns:

- `id`
- `project_id`
- `parent_asset_id`
- `slug`
- `name`
- `asset_type`
- `description`
- `generation_prompt`
- `negative_prompt`
- `preserve_attributes_json`
- `attributes_json`
- `provider_metadata_json`
- `revision`
- `approval_status`
- `review_notes`
- `metadata_json`
- `created_at`
- `updated_at`

Establish a relationship to `projects`.

Establish an optional self-referencing relationship using `parent_asset_id`.

This will allow an asset such as `lorelei-cowboy` to inherit its character identity from the master `lorelei` asset.

The asset registry must remain independent of any particular image-generation provider.

Provider-specific information should be isolated in metadata rather than becoming a requirement for all assets.

#### 5.7 `asset_references`

Stores original reference photographs, generated character samples and other visual references associated with an asset.

Proposed columns:

- `id`
- `asset_id`
- `image_id`
- `reference_type`
- `label`
- `description`
- `local_path`
- `remote_url`
- `file_checksum`
- `mime_type`
- `sort_order`
- `approval_status`
- `is_primary`
- `metadata_json`
- `created_at`
- `updated_at`

Establish relationships to `assets` and, optionally, `images`.

An original user-supplied photograph may have a local path without an associated generated image record.

A generated reference image should be capable of referencing an existing `images` record.

Do not store large binary image files in the database.

#### 5.8 `shot_assets`

Associates reusable visual assets with individual shots.

This is a many-to-many relationship table.

Proposed columns:

- `id`
- `shot_id`
- `asset_id`
- `role`
- `placement_notes`
- `continuity_notes`
- `reference_priority`
- `metadata_json`
- `created_at`

Example asset roles:

- Primary subject
- Secondary subject
- Background character
- Location
- Vehicle
- Prop
- Costume
- Style reference

Establish relationships to `shots` and `assets`.

Allow a shot to contain multiple characters, props and other assets.

Prevent accidental duplicate associations while permitting legitimate distinct roles when appropriate.

#### 5.9 `images`

Represents an individual generated image or other reusable production image.

Proposed columns:

- `id`
- `project_id`
- `job_attempt_id`
- `source_image_id`
- `image_type`
- `version_number`
- `title`
- `description`
- `local_path`
- `storage_object_key`
- `remote_url`
- `file_checksum`
- `mime_type`
- `width`
- `height`
- `file_size_bytes`
- `provider`
- `model`
- `generation_seed`
- `prompt`
- `negative_prompt`
- `generation_settings_json`
- `approval_status`
- `quality_score`
- `quality_report_json`
- `review_notes`
- `metadata_json`
- `created_at`
- `updated_at`

Establish a relationship to `projects`.

Support an optional relationship to the job attempt that produced the image.

Support an optional self-referencing relationship to the source image from which a revision or variation was generated.

Preserve all image versions.

Generating a replacement image must never require deleting or overwriting the previous image.

The image must be independently reusable by multiple shots or visual assets.

Storage fields should accommodate both local files and optional future DigitalOcean Spaces/CDN storage.

Do not upload any files to DigitalOcean during this task.

Do not store signed URLs containing credentials or access tokens.

#### 5.10 `jobs`

Represents a general-purpose production job.

The job queue should eventually accommodate:

- Book analysis
- Audio alignment
- Scene planning
- Shot planning
- Asset discovery
- Asset generation
- Prompt generation
- Image generation
- Image inspection
- Video rendering

Proposed columns:

- `id`
- `project_id`
- `book_id`
- `scene_id`
- `shot_id`
- `asset_id`
- `image_id`
- `parent_job_id`
- `job_type`
- `status`
- `priority`
- `provider`
- `model`
- `source_text`
- `prompt`
- `input_json`
- `result_json`
- `error_code`
- `error_message`
- `attempt_count`
- `max_attempts`
- `estimated_credits`
- `estimated_cost`
- `currency`
- `scheduled_at`
- `queued_at`
- `started_at`
- `completed_at`
- `locked_at`
- `locked_by`
- `lock_expires_at`
- `created_at`
- `updated_at`

The project relationship is required.

The other target relationships should be nullable because different job types operate on different entities.

Use the following initial job status convention:

- `0` = Created
- `1` = Queued / authorized for processing
- `2` = Done
- `3` = Processing
- `4` = Paused
- `5` = Cancelled
- `9` = Error

New jobs must default to status `0`.

A newly created job must not automatically become authorized for paid API execution.

Index the job status, priority and scheduling fields appropriately for future queue polling.

The locking fields are intended to support future worker concurrency and recovery from interrupted processes.

Do not implement the actual job worker during this task.

#### 5.11 `job_attempts`

Stores the history of individual execution attempts for a job.

Proposed columns:

- `id`
- `job_id`
- `attempt_number`
- `status`
- `provider`
- `model`
- `external_job_id`
- `idempotency_key`
- `submitted_prompt`
- `submitted_negative_prompt`
- `request_json`
- `response_json`
- `reference_snapshot_json`
- `request_artifact_path`
- `response_artifact_path`
- `http_status_code`
- `error_code`
- `error_message`
- `started_at`
- `completed_at`
- `duration_ms`
- `created_at`

Establish a relationship to `jobs`.

The combination of job ID and attempt number must be unique.

Record the exact generation inputs and reference information needed to understand how an image was created.

Future implementations must redact credentials, authorization headers and sensitive signed URLs from persisted requests and responses.

Each attempt should remain historically available after a job is retried or revised.

Do not discard unsuccessful attempts.

The external job ID and idempotency fields will eventually help us reconcile interrupted API operations and avoid unnecessary duplicate requests.

#### 5.12 `usage_ledger`

Records actual and estimated API usage and production costs.

Proposed columns:

- `id`
- `project_id`
- `job_id`
- `job_attempt_id`
- `provider`
- `model`
- `operation`
- `account_alias`
- `input_tokens`
- `output_tokens`
- `image_count`
- `audio_seconds`
- `credits_consumed`
- `estimated_cost`
- `actual_cost`
- `currency`
- `billing_status`
- `usage_source`
- `external_usage_id`
- `billing_period_start`
- `billing_period_end`
- `metadata_json`
- `incurred_at`
- `created_at`

Establish relationships to the appropriate project, job and job attempt.

Allow accounting records that are not associated with a particular job attempt.

Use nullable fields for unavailable usage measurements. An unknown actual cost must not be represented as zero.

Distinguish estimated usage, provider-reported usage and subsequently reconciled usage.

Support fractional provider credits.

Do not store API keys or secrets as account identifiers. Use descriptive account aliases.

Design the ledger so future implementations can query usage by provider, project, operation, date range and billing period.

Avoid double-counting estimated and subsequently confirmed charges for the same operation. Document the proposed reconciliation approach.

Do not implement billing integrations or automated credit purchases during this task.

### 6. Database relationships and integrity

Design foreign-key relationships carefully.

In particular:

- A project may contain multiple books.
- A book may contain multiple alignment records, scenes and shots.
- A scene may contain multiple shots.
- An asset may have multiple variants and references.
- A shot may reference multiple assets.
- An image may be reused by multiple shots.
- A job may have multiple attempts.
- A job attempt may produce multiple images and usage records.

Some relationships introduce circular table-creation dependencies, particularly those involving jobs, job attempts, images and active shot images.

Resolve these dependencies by creating the base tables in an appropriate order and adding deferred foreign-key constraints after their target tables exist.

Ensure the deferred-constraint operations are themselves safe to rerun.

Prefer restrictive deletion behavior for historically significant production data. Do not introduce broad cascading deletions that could accidentally erase images, generation histories or accounting records.

Ensure that the data model does not permit cross-project associations to pass unnoticed. Use database constraints where practical and document integrity requirements that must eventually be enforced by application code.

Use appropriate constraints for nonnegative timing values and valid start/end ranges where supported by the database server.

The future timeline validator will be responsible for identifying gaps and unintended overlaps between shots.

### 7. Status conventions

Keep job execution status separate from creative approval status.

Use the following proposed approval convention:

- `0` = Unreviewed
- `1` = Approved
- `2` = Rejected
- `3` = Requires review

Apply this convention consistently to shots, images, assets and asset references where relevant.

A successful image-generation job does not automatically imply that the resulting image has been creatively approved.

Document all status conventions in the schema documentation.

### 8. Initial data

After successfully creating the schema, insert one minimal project record:

- Slug: `lorelei`
- Name: `Lorelei`
- Description: Illustrated audiobook production for the Lorelei novel.

Make this operation idempotent.

If a Lorelei project record already exists, leave its existing values untouched.

Do not create placeholder character records, speculative shot definitions, fabricated alignment data or artificial accounting records.

Do not import the six manuscripts or audiobook files during this task.

We will develop dedicated import tools later.

### 9. Schema documentation

Create:

`docs/DATABASE_SCHEMA.md`

This document should include:

- Database architecture overview.
- Database engine and confirmed server version.
- Table descriptions.
- Actual column definitions and data types.
- Primary and foreign keys.
- Indexes and unique constraints.
- Status conventions.
- Relationship diagram using Mermaid syntax.
- Important integrity requirements.
- Schema assumptions.
- Known limitations.
- Items deliberately deferred to later phases.
- Initialization and verification commands.

Ensure the documentation describes the actual implemented schema rather than merely repeating the proposed schema from this prompt.

### 10. Update project documentation

Update the following documents as appropriate:

- `docs/ARCHITECTURE.md`
- `docs/DECISIONS.md`
- `docs/PROJECT_STATUS.md`
- `docs/Phase 0/PLAN.md`
- `docs/Phase 0/NOTES.md`

Record the following decisions:

- StoryFrame will use the existing DigitalOcean managed database rather than SQLite.
- StoryFrame will maintain a single database without separate development and production environments.
- The initial database schema consists of twelve tables.
- The database initialization task has been brought forward from Phase 1 into Phase 0.
- The application remains CLI-driven.
- PHP is being used for database initialization because working reference implementations are already available.
- The choice of PHP for this utility does not require the remainder of StoryFrame to be implemented in PHP.
- The copied AtomicFlix scripts are reference material rather than required application dependencies.

Do not modify `docs/0 - concept.md`.

It is a historical document containing the original project vision.

Do not mark Phase 0 or Phase 1 as complete.

### 11. Execution and verification

Once the initialization script has been implemented:

1. Perform a PHP syntax check.
2. Inspect the generated SQL for obvious compatibility and dependency problems.
3. Execute the script in dry-run mode.
4. Confirm that the configured and selected database is `storyframe`.
5. Confirm that the target database is empty or contains only compatible StoryFrame tables.
6. Execute the initialization script against the verified StoryFrame database.
7. Inspect the resulting database schema.
8. Execute the verification mode.
9. Execute the initialization script a second time to demonstrate idempotency.
10. Verify that all expected tables and constraints exist.
11. Verify that exactly one Lorelei project record exists.

The project owner has authorized the creation of tables and the minimal Lorelei project record in the `storyframe` database.

No authorization is granted to modify the neighboring AtomicFlix database or any other database.

If unexpected tables, incompatible existing structures, connection errors, insufficient permissions or ambiguous database selection are encountered, stop and report the issue.

Do not weaken database-name verification or TLS settings to bypass an error.

### 12. Scope restrictions

This task is limited to initial database infrastructure and documentation.

Do not:

- Implement the StoryFrame production pipeline.
- Implement API provider integrations.
- Execute paid API requests.
- Generate images.
- Upload reference photographs.
- Upload files to DigitalOcean Spaces.
- Import the manuscripts or audiobooks.
- Implement the job execution worker.
- Create a frontend or web interface.
- Install unnecessary dependencies.
- Modify the neighboring AtomicFlix project.
- Execute destructive database operations.
- Expose environment credentials.
- Begin implementing the next roadmap task.

Avoid overengineering. We want a sound initial schema that can evolve through subsequent migrations as we learn more.

### 13. Acceptance criteria

This task is complete when:

- `scripts/create_storyframe_db.php` exists.
- The script connects using the six specified database environment variables.
- No development/production selector is required.
- The target database is verified before modification.
- All twelve initial tables exist.
- Appropriate relationships, indexes and constraints exist.
- A single Lorelei project record exists.
- Dry-run mode operates without schema changes.
- Verification mode operates without schema changes.
- Repeated initialization does not destroy or duplicate existing data.
- The actual schema is documented.
- Relevant project documents reflect the architectural changes.
- No paid API calls have been performed.
- No credentials have been exposed.

### 14. Completion response

Provide a detailed completion report containing:

- Files created.
- Files modified.
- Database engine and server version.
- Database connection verification results, without credentials.
- Tables created.
- Significant relationships and indexes.
- Initial data inserted.
- Commands executed.
- Actual test results.
- Idempotency verification results.
- Deviations from the proposed schema and reasons.
- Assumptions made.
- Known limitations.
- Outstanding issues.
- Recommended next development step.

Clearly distinguish between tasks that were actually executed and tasks that were merely prepared.

Save the completion report as:

`docs/Phase 0/Prompt 02 - Response.md`

Update `docs/PROJECT_STATUS.md` to reflect the actual outcome.

Stop after completing this task.