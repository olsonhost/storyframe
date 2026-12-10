# StoryFrame — Phase 0, Prompt 03
## Source Material Import and Registration

**Date:** December 10, 2026

### 1. Project context

We are continuing development of StoryFrame, our automated illustrated audiobook production engine.

Phase 0, Prompt 02 has been successfully completed.

StoryFrame now has:

- A DigitalOcean managed MySQL database named `storyframe`.
- MySQL server version 8.4.11.
- Verified database connectivity using TLS.
- Twelve initialized relational database tables.
- A single initial project record with slug `lorelei`.
- An idempotent PHP database initialization utility.
- Database schema and architectural documentation.

Before beginning, review:

- `docs/0 - concept.md`
- `docs/ROADMAP.md`
- `docs/ARCHITECTURE.md`
- `docs/DATABASE_SCHEMA.md`
- `docs/DECISIONS.md`
- `docs/PROJECT_STATUS.md`
- `docs/Phase 0/PLAN.md`
- `docs/Phase 0/Prompt 02 - Response.md`

Inspect the actual repository structure and implemented database schema before making architectural assumptions.

### 2. Objective

Implement a reusable source material importer that registers manuscripts and their corresponding audiobook recordings within a StoryFrame project.

Our first production, Lorelei, consists of six books:

1. Moving Day — `moving-day`
2. Savant — `savant`
3. Psyche — `psyche`
4. Womp Womp — `womp-womp`
5. The Proxy — `the-proxy`
6. Showdown — `showdown`

Each book has a manuscript and a corresponding MP3 audiobook recording.

The combined manuscript contains approximately 84,000 words, and the combined audiobook duration is approximately ten hours.

These values are historical estimates. Calculate actual values from the supplied source files.

Today's objective is source registration, metadata extraction, validation and reporting.

Do not perform AI analysis or audio alignment.

### 3. Inspect source files

Inspect the following directories:

- `projects/lorelei/manuscripts/`
- `projects/lorelei/audio/`

Identify the available manuscript and audiobook files.

The preferred manuscript format is UTF-8 Markdown or plain text.

The preferred audiobook format is MP3.

Do not rename, move, delete or modify existing source files.

Do not assume that filenames exactly match the examples in the original concept documents.

If a manuscript-to-audio pairing is ambiguous, report the ambiguity rather than guessing.

If some or all files have not yet been supplied, implement the importer and manifest infrastructure, document the missing files, and proceed with appropriate non-production tests.

### 4. Project manifest

Create or populate:

`projects/lorelei/project.yaml`

The manifest should describe:

- Manifest schema version.
- Project slug.
- Project name.
- Language.
- Project description.
- Ordered collection of books.
- Book sequence number.
- Book slug.
- Book title.
- Manuscript relative path.
- Audiobook relative path.
- Optional book metadata.

The manifest must reference actual source filenames where these can be verified.

If files are missing, clearly identify provisional paths.

All manuscript and audio paths should be relative to the project directory.

Use YAML as the human-editable project manifest format.

Do not hardcode the Lorelei book definitions into the generic importer.

Future projects should be importable using their own manifests without requiring changes to Python source code.

Document the manifest format and validation rules.

### 5. Minimal Python infrastructure

Inspect the existing Python environment.

Determine:

- Installed Python version.
- Whether a suitable virtual environment already exists.
- Existing dependency management configuration.
- Availability of FFmpeg and FFprobe.
- Whether existing StoryFrame Python package files have been created.

Preserve existing infrastructure where practical.

Use the proposed `src/storyframe/` package structure.

Create only the minimal Python infrastructure necessary for this task.

Use appropriate existing or lightweight dependencies for:

- YAML parsing.
- MySQL connectivity.
- `.env` configuration.

Prefer the Python standard library for:

- SHA-256 checksums.
- File and directory operations.
- Subprocess execution.
- JSON processing.
- CLI argument parsing.
- Logging.
- Date and time handling.

Record dependencies in the project's dependency configuration.

Do not introduce a web framework, ORM, task queue framework or unnecessary application infrastructure.

### 6. Database connection

Implement a small reusable Python database connection module for StoryFrame.

Use the existing project-root `.env` variables:

- `DB_HOST`
- `DB_NAME`
- `DB_USER`
- `DB_PASS`
- `DB_CHARSET`
- `DB_PORT`

Inspect `scripts/create_storyframe_db.php` and the existing PHP connection implementation for reference.

Use the existing `ca-certificate.crt` and equivalent secure TLS configuration.

Enable server certificate and identity verification where supported by the selected connector.

StoryFrame uses one database only.

Do not introduce development or production database selectors.

Verify that the configured database name and actual selected database are both exactly `storyframe`.

Abort if this verification fails.

Do not expose credentials, modify `.env`, weaken TLS verification or connect to the neighboring AtomicFlix database.

Use parameterized database queries.

### 7. Implement the source importer

Implement a generic source material import command.

The preferred CLI interface is:

`python -m storyframe import lorelei --dry-run`

`python -m storyframe import lorelei`

`python -m storyframe import lorelei --verify`

If the existing project structure requires an initial package installation or a slightly different invocation, document the actual command.

Keep the implementation reusable rather than placing all functionality into a single monolithic script.

Separate responsibilities for:

- Manifest loading and validation.
- Source file inspection.
- Audio metadata extraction.
- Checksum calculation.
- Database registration.
- Import reporting.

A thin utility wrapper under `/scripts` is acceptable if helpful, but the reusable logic should reside within the StoryFrame Python package.

### 8. Manifest validation

Before modifying the database:

- Validate the manifest format and version.
- Validate the project slug.
- Confirm the project exists in the database.
- Validate book sequence numbers and slugs.
- Detect duplicate book identifiers.
- Validate required fields.
- Resolve source file paths.
- Confirm that source paths remain within the intended project directory.
- Verify that each source path identifies a readable regular file.
- Verify supported file formats.

Validate the complete manifest before beginning database writes.

An invalid or incomplete manifest should produce actionable error messages.

Do not silently import an incomplete set of books unless a future explicitly authorized partial-import mode is implemented.

### 9. Manuscript inspection

For each manuscript, calculate or determine:

- Relative path.
- File format.
- File size in bytes.
- SHA-256 checksum.
- Text encoding.
- Approximate word count.
- Character count.
- Modification timestamp in UTC.

Support Markdown and plain-text manuscripts initially.

Use a documented, deterministic word-counting method.

Do not describe the count as equivalent to Microsoft Word or another publishing application unless this has been verified.

Do not modify the original manuscript.

Do not perform AI analysis.

Do not attempt full manuscript normalization during this task.

Leave `normalized_manuscript_path` unset unless a separately established normalized manuscript already exists and its provenance can be verified.

If unsupported source formats are encountered, report them and recommend an appropriate future import extension.

### 10. Audiobook inspection

Use FFprobe to inspect each audiobook file.

Extract the following information where available:

- Relative file path.
- SHA-256 checksum.
- File size in bytes.
- Audio duration in integer milliseconds.
- Audio codec.
- Container format.
- Sample rate.
- Number of channels.
- Bitrate.
- Relevant embedded metadata.
- Modification timestamp in UTC.

Use FFprobe's machine-readable JSON output.

Confirm that the file contains a valid audio stream and a positive duration.

Handle FFprobe errors clearly.

Do not convert, normalize, split or re-encode the audiobook.

Document how duration is obtained and rounded.

### 11. Register books in the database

Inspect the actual `books` table created during Prompt 02.

Populate the appropriate existing columns, including:

- `project_id`
- `slug`
- `sequence_number`
- `title`
- `description`, where supplied
- `manuscript_path`
- `manuscript_checksum`
- `audio_path`
- `audio_checksum`
- `audio_duration_ms`
- `word_count`
- `language`
- `metadata_json`

Use structured metadata for additional source properties that do not already have dedicated columns.

Include an import metadata schema version.

Do not overwrite unrelated existing metadata.

Use the actual status conventions already established in the database documentation.

Do not introduce schema changes unless an essential incompatibility is discovered. Report any such incompatibility before proceeding.

Register all six Lorelei books when their source files are available and valid.

Use an appropriate transaction for related database writes.

Do not insert placeholder book records with fabricated checksums or durations.

### 12. Idempotency and source change detection

Repeated imports of unchanged source files must not create duplicate books.

Use stable project and book identifiers rather than filenames as the primary means of identifying existing book records.

Compare newly calculated source checksums against the existing database values.

Classify existing books as:

- Unchanged.
- Relocated, where file contents are unchanged.
- Metadata changed.
- Manuscript changed.
- Audiobook changed.
- Both sources changed.
- Source missing or invalid.

Unchanged books should not require unnecessary database writes.

If a source file has changed, report the original and new checksum values and flag the book as requiring source review.

Do not silently replace previously registered source fingerprints.

Do not delete, invalidate or overwrite existing alignment, scene, shot, image, job or usage records.

For this initial implementation, it is acceptable to refuse changed-source updates entirely and defer explicit source revision acceptance to a subsequent task.

Document the intended future source revision workflow.

### 13. CLI modes

Implement three modes.

#### Normal import

- Validate the manifest and all required source files.
- Calculate metadata and checksums.
- Register new books.
- Leave unchanged books intact.
- Refuse unauthorized source changes.
- Display a summary of the actual results.

#### Dry run

- Perform validation and metadata extraction.
- Identify proposed inserts and updates.
- Display existing-source discrepancies.
- Perform no database writes.

#### Verify

- Confirm manifest consistency.
- Verify registered book records.
- Check source file availability.
- Recalculate checksums.
- Compare relevant registered metadata.
- Report discrepancies.
- Perform no database writes.

Return nonzero exit codes for validation failures and unresolved discrepancies.

### 14. Production inventory report

Implement a read-only project inventory report.

Suggested CLI command:

`python -m storyframe status lorelei`

The report should display:

- Project name and slug.
- Number of registered books.
- Book sequence numbers and titles.
- Manuscript word counts.
- Audiobook durations in hours, minutes and seconds.
- Manuscript and audio file availability.
- Total word count.
- Total audiobook duration.
- Total source file sizes where available.

Also calculate illustrative image requirements using the actual total narration duration at average shot durations of:

- 10 seconds.
- 15 seconds.
- 20 seconds.
- 25 seconds.
- 30 seconds.

Round estimated image counts upward.

Clearly label these as planning estimates rather than generated shot definitions.

Do not create image jobs as part of the report.

### 15. Testing

Test the implementation using a combination of isolated local tests and the authorized StoryFrame database.

Include tests for:

- Valid manifest loading.
- Invalid or duplicate book definitions.
- Missing source files.
- Unsupported manuscript formats.
- Invalid audio files.
- Deterministic checksum calculation.
- File path validation.
- FFprobe metadata extraction.
- Dry-run behavior.
- Successful registration.
- Repeated import of unchanged sources.
- Detection of a changed source checksum.
- Read-only verification.
- Production inventory totals.

Use temporary test fixtures for source modification tests.

Do not modify the actual Lorelei manuscripts or MP3 files to test change detection.

Do not create artificial production records in the Lorelei project.

Use mocks or isolated tests where appropriate.

If all six real books are available, execute the actual import and verify that exactly six correctly registered book records exist for Lorelei.

If source files are unavailable, clearly distinguish completed importer implementation from pending production import.

### 16. Documentation

Create:

`docs/SOURCE_IMPORT.md`

Document:

- Supported source formats.
- Project manifest structure.
- Directory and naming conventions.
- Python prerequisites and dependencies.
- Environment setup.
- CLI commands.
- Metadata extraction.
- Checksum calculation.
- Database registration.
- Source-change detection.
- Error handling.
- Known limitations.
- Future normalization and source revision requirements.

Update:

- `docs/ARCHITECTURE.md`
- `docs/PROJECT_STATUS.md`
- `docs/DECISIONS.md`, where appropriate
- `docs/Phase 0/PLAN.md`
- `docs/Phase 0/NOTES.md`

Record that this initial portion of the source import functionality has been brought forward from Phase 2 into Phase 0.

Do not mark Phase 2 as complete.

Preserve the original concept document.

Ensure source files, credentials and large generated media files are appropriately excluded from version control without accidentally excluding project manifests and documentation.

### 17. Scope restrictions

Do not:

- Execute paid API calls.
- Call ElevenLabs or any image-generation service.
- Perform forced alignment.
- Perform AI manuscript analysis.
- Generate scene or shot definitions.
- Create image generation jobs.
- Upload files to DigitalOcean Spaces.
- Modify source manuscripts or audiobook files.
- Implement a web interface.
- Modify the neighboring AtomicFlix project.
- Execute destructive database operations.
- Expose credentials.
- Begin implementing the next roadmap task.

Our objective is a small, reliable, reusable source registration system.

### 18. Acceptance criteria

The implementation is complete when:

- A valid project manifest can be loaded.
- The importer can inspect manuscripts and audiobook recordings.
- SHA-256 checksums are calculated.
- Manuscript word counts are calculated.
- Audio durations are extracted using FFprobe.
- Source metadata can be registered in the existing database.
- Repeated imports do not create duplicates.
- Changed source files are detected safely.
- Dry-run and verification modes perform no database writes.
- The project inventory report works.
- Relevant documentation is updated.
- No paid API requests have been executed.

Where the twelve actual source files are available, successful registration and verification of all six Lorelei books is an additional required production acceptance criterion.

### 19. Completion response

Provide a detailed completion report containing:

- Files created and modified.
- Python environment and dependencies.
- Actual command-line invocation examples.
- Source files discovered.
- Database connectivity verification.
- Import results.
- Actual manuscript word counts.
- Actual audiobook durations.
- Total production statistics.
- Idempotency verification.
- Test results.
- Deviations from this prompt.
- Known limitations.
- Outstanding issues.
- Recommended next task.

Save the report as:

`docs/Phase 0/Prompt 03 - Response.md`

Update `docs/PROJECT_STATUS.md` to reflect the actual implementation and import status.

Stop after completing this task.