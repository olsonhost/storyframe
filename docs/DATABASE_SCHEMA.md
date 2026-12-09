# StoryFrame — Database Schema

**Date:** 2026-12-09
**Status:** Initial Implementation (Phase 0)

## 1. Overview
StoryFrame uses a single DigitalOcean managed MySQL database named `storyframe`. The architecture follows a relational model with strong foreign key constraints and JSON columns for flexible metadata.

**Database Engine:** InnoDB
**Server Version:** 8.4.11
**Charset:** utf8mb4 / utf8mb4_unicode_ci

## 2. Table Descriptions

### 2.1 `projects`
Represents a complete StoryFrame production.
- `id`: BIGINT UNSIGNED, PK
- `slug`: VARCHAR(100), UNIQUE (e.g., 'lorelei')
- `name`: VARCHAR(255)
- `description`: TEXT
- `project_path`: VARCHAR(255) (Relative path within the environment)
- `language`: VARCHAR(50)
- `visual_style`: VARCHAR(100)
- `status`: TINYINT (0: Active, etc.)
- `config_json`: JSON
- `metadata_json`: JSON
- `created_at`: TIMESTAMP
- `updated_at`: TIMESTAMP

### 2.2 `books`
Individual books or episodes within a project.
- `id`: BIGINT UNSIGNED, PK
- `project_id`: BIGINT UNSIGNED, FK -> projects
- `slug`: VARCHAR(100), UNIQUE with project_id
- `sequence_number`: INT, UNIQUE with project_id
- `title`: VARCHAR(255)
- `description`: TEXT
- `manuscript_path`: VARCHAR(255)
- `normalized_manuscript_path`: VARCHAR(255)
- `manuscript_checksum`: VARCHAR(64)
- `audio_path`: VARCHAR(255)
- `audio_checksum`: VARCHAR(64)
- `audio_duration_ms`: BIGINT
- `word_count`: INT
- `language`: VARCHAR(50)
- `status`: TINYINT
- `metadata_json`: JSON

### 2.3 `alignments`
Timing information for narrated words.
- `id`: BIGINT UNSIGNED, PK
- `book_id`: BIGINT UNSIGNED, FK -> books
- `alignment_version`: INT
- `sequence_number`: INT
- `text`: TEXT
- `start_ms`: BIGINT
- `end_ms`: BIGINT
- `character_start`: INT
- `character_end`: INT
- `confidence`: DECIMAL(5,4)
- `provider`: VARCHAR(100)
- `model`: VARCHAR(100)
- `metadata_json`: JSON

### 2.4 `scenes`
Logical narrative scenes identified in the manuscript.
- `id`: BIGINT UNSIGNED, PK
- `book_id`: BIGINT UNSIGNED, FK -> books
- `sequence_number`: INT
- `chapter_identifier`: VARCHAR(100)
- `title`: VARCHAR(255)
- `summary`: TEXT
- `source_text`: LONGTEXT
- `character_start`: INT
- `character_end`: INT
- `start_ms`: BIGINT
- `end_ms`: BIGINT
- `location_description`: TEXT
- `time_of_day`: VARCHAR(100)
- `mood`: VARCHAR(100)
- `continuity_json`: JSON
- `metadata_json`: JSON

### 2.5 `shots`
Planned image placements on the timeline.
- `id`: BIGINT UNSIGNED, PK
- `book_id`: BIGINT UNSIGNED, FK -> books
- `scene_id`: BIGINT UNSIGNED, FK -> scenes
- `sequence_number`: INT
- `slug`: VARCHAR(100)
- `title`: VARCHAR(255)
- `source_text`: LONGTEXT
- `character_start`: INT
- `character_end`: INT
- `start_ms`: BIGINT
- `end_ms`: BIGINT
- `director_notes`: TEXT
- `cinematographer_notes`: TEXT
- `original_prompt`: TEXT
- `revised_prompt`: TEXT
- `negative_prompt`: TEXT
- `prompt_revision`: INT
- `shot_type`: VARCHAR(100)
- `camera_angle`: VARCHAR(100)
- `lighting`: VARCHAR(100)
- `mood`: VARCHAR(100)
- `style`: VARCHAR(100)
- `continuity_json`: JSON
- `generation_settings_json`: JSON
- `active_image_id`: BIGINT UNSIGNED, FK -> images (Nullable)
- `approval_status`: TINYINT (Status Convention Applies)
- `review_notes`: TEXT
- `metadata_json`: JSON

### 2.6 `assets`
Reusable visual assets (Characters, Locations, etc.).
- `id`: BIGINT UNSIGNED, PK
- `project_id`: BIGINT UNSIGNED, FK -> projects
- `parent_asset_id`: BIGINT UNSIGNED, FK -> assets (Self-reference for variants)
- `slug`: VARCHAR(100)
- `name`: VARCHAR(255)
- `asset_type`: VARCHAR(50) (Character, Location, Vehicle, etc.)
- `description`: TEXT
- `generation_prompt`: TEXT
- `negative_prompt`: TEXT
- `preserve_attributes_json`: JSON
- `attributes_json`: JSON
- `provider_metadata_json`: JSON
- `revision`: INT
- `approval_status`: TINYINT
- `review_notes`: TEXT
- `metadata_json`: JSON

### 2.7 `asset_references`
Reference photos or generated samples for assets.
- `id`: BIGINT UNSIGNED, PK
- `asset_id`: BIGINT UNSIGNED, FK -> assets
- `image_id`: BIGINT UNSIGNED, FK -> images (Nullable)
- `reference_type`: VARCHAR(50)
- `label`: VARCHAR(255)
- `description`: TEXT
- `local_path`: VARCHAR(255)
- `remote_url`: VARCHAR(255)
- `file_checksum`: VARCHAR(64)
- `mime_type`: VARCHAR(100)
- `sort_order`: INT
- `approval_status`: TINYINT
- `is_primary`: BOOLEAN
- `metadata_json`: JSON

### 2.8 `shot_assets`
Many-to-many association between shots and assets.
- `id`: BIGINT UNSIGNED, PK
- `shot_id`: BIGINT UNSIGNED, FK -> shots
- `asset_id`: BIGINT UNSIGNED, FK -> assets
- `role`: VARCHAR(100) (Primary subject, etc.)
- `placement_notes`: TEXT
- `continuity_notes`: TEXT
- `reference_priority`: INT
- `metadata_json`: JSON

### 2.9 `images`
Generated or production images.
- `id`: BIGINT UNSIGNED, PK
- `project_id`: BIGINT UNSIGNED, FK -> projects
- `job_attempt_id`: BIGINT UNSIGNED, FK -> job_attempts (Nullable)
- `source_image_id`: BIGINT UNSIGNED, FK -> images (Self-reference for variations)
- `image_type`: VARCHAR(50)
- `version_number`: INT
- `title`: VARCHAR(255)
- `description`: TEXT
- `local_path`: VARCHAR(255)
- `storage_object_key`: VARCHAR(255)
- `remote_url`: VARCHAR(255)
- `file_checksum`: VARCHAR(64)
- `mime_type`: VARCHAR(100)
- `width`: INT
- `height`: INT
- `file_size_bytes`: BIGINT
- `provider`: VARCHAR(100)
- `model`: VARCHAR(100)
- `generation_seed`: BIGINT
- `prompt`: TEXT
- `negative_prompt`: TEXT
- `generation_settings_json`: JSON
- `approval_status`: TINYINT
- `quality_score`: DECIMAL(5,4)
- `quality_report_json`: JSON
- `review_notes`: TEXT
- `metadata_json`: JSON

### 2.10 `jobs`
Production jobs (Analysis, Generation, Rendering, etc.).
- `id`: BIGINT UNSIGNED, PK
- `project_id`: BIGINT UNSIGNED, FK -> projects
- `book_id`: BIGINT UNSIGNED, FK -> books (Nullable)
- `scene_id`: BIGINT UNSIGNED, FK -> scenes (Nullable)
- `shot_id`: BIGINT UNSIGNED, FK -> shots (Nullable)
- `asset_id`: BIGINT UNSIGNED, FK -> assets (Nullable)
- `image_id`: BIGINT UNSIGNED, FK -> images (Nullable)
- `parent_job_id`: BIGINT UNSIGNED, FK -> jobs (Nullable)
- `job_type`: VARCHAR(50)
- `status`: TINYINT (Status Convention Applies)
- `priority`: INT
- `provider`: VARCHAR(100)
- `model`: VARCHAR(100)
- `source_text`: LONGTEXT
- `prompt`: TEXT
- `input_json`: JSON
- `result_json`: JSON
- `error_code`: VARCHAR(100)
- `error_message`: TEXT
- `attempt_count`: INT
- `max_attempts`: INT
- `estimated_credits`: DECIMAL(12,4)
- `estimated_cost`: DECIMAL(12,4)
- `currency`: CHAR(3)
- `scheduled_at`: TIMESTAMP
- `queued_at`: TIMESTAMP
- `started_at`: TIMESTAMP
- `completed_at`: TIMESTAMP
- `locked_at`: TIMESTAMP
- `locked_by`: VARCHAR(255)
- `lock_expires_at`: TIMESTAMP

### 2.11 `job_attempts`
History of individual execution attempts for a job.
- `id`: BIGINT UNSIGNED, PK
- `job_id`: BIGINT UNSIGNED, FK -> jobs
- `attempt_number`: INT
- `status`: TINYINT
- `provider`: VARCHAR(100)
- `model`: VARCHAR(100)
- `external_job_id`: VARCHAR(255)
- `idempotency_key`: VARCHAR(255)
- `submitted_prompt`: TEXT
- `submitted_negative_prompt`: TEXT
- `request_json`: JSON
- `response_json`: JSON
- `reference_snapshot_json`: JSON
- `request_artifact_path`: VARCHAR(255)
- `response_artifact_path`: VARCHAR(255)
- `http_status_code`: INT
- `error_code`: VARCHAR(100)
- `error_message`: TEXT
- `started_at`: TIMESTAMP
- `completed_at`: TIMESTAMP
- `duration_ms`: INT

### 2.12 `usage_ledger`
Actual and estimated API usage costs.
- `id`: BIGINT UNSIGNED, PK
- `project_id`: BIGINT UNSIGNED, FK -> projects
- `job_id`: BIGINT UNSIGNED, FK -> jobs (Nullable)
- `job_attempt_id`: BIGINT UNSIGNED, FK -> job_attempts (Nullable)
- `provider`: VARCHAR(100)
- `model`: VARCHAR(100)
- `operation`: VARCHAR(100)
- `account_alias`: VARCHAR(100)
- `input_tokens`: INT
- `output_tokens`: INT
- `image_count`: INT
- `audio_seconds`: INT
- `credits_consumed`: DECIMAL(12,4)
- `estimated_cost`: DECIMAL(12,4)
- `actual_cost`: DECIMAL(12,4)
- `currency`: CHAR(3)
- `billing_status`: VARCHAR(50)
- `usage_source`: VARCHAR(50)
- `external_usage_id`: VARCHAR(255)
- `billing_period_start`: TIMESTAMP
- `billing_period_end`: TIMESTAMP
- `metadata_json`: JSON
- `incurred_at`: TIMESTAMP

## 3. Status Conventions

### 3.1 Job Status
- `0`: Created
- `1`: Queued / Authorized
- `2`: Done
- `3`: Processing
- `4`: Paused
- `5`: Cancelled
- `9`: Error

### 3.2 Approval Status
- `0`: Unreviewed
- `1`: Approved
- `2`: Rejected
- `3`: Requires review

## 4. Relationship Diagram (Mermaid)

```mermaid
erDiagram
    PROJECT ||--o{ BOOK : contains
    PROJECT ||--o{ ASSET : defines
    PROJECT ||--o{ IMAGE : owns
    PROJECT ||--o{ JOB : tracks
    PROJECT ||--o{ USAGE_LEDGER : bills
    
    BOOK ||--o{ ALIGNMENT : synchronizes
    BOOK ||--o{ SCENE : contains
    BOOK ||--o{ SHOT : timeline
    
    SCENE ||--o{ SHOT : contains
    
    SHOT ||--o{ SHOT_ASSET : references
    ASSET ||--o{ SHOT_ASSET : used_in
    ASSET ||--o{ ASSET_REFERENCE : references
    ASSET ||--o{ ASSET : variants
    
    SHOT }o--o| IMAGE : active_image
    ASSET_REFERENCE }o--o| IMAGE : generated_ref
    IMAGE ||--o| JOB_ATTEMPT : produced_by
    IMAGE ||--o| IMAGE : variation_of
    
    JOB ||--o{ JOB_ATTEMPT : executes
    JOB ||--o| JOB : parent
    JOB_ATTEMPT ||--o{ USAGE_LEDGER : incurs
```

## 5. Implementation Notes
- **Portable Paths:** File path columns store paths relative to project or storage roots.
- **Timing:** All timing fields (`_ms`) use BIGINT for millisecond precision.
- **Constraints:** `RESTRICT` is preferred for production data; `CASCADE` is used for transient associations (e.g., `shot_assets` when a shot is deleted).
- **Idempotency:** Initialization script uses `CREATE TABLE IF NOT EXISTS` and `INSERT IGNORE`.

## 6. Initialization Commands
```bash
php scripts/create_storyframe_db.php          # Initialize/Update
php scripts/create_storyframe_db.php --dry-run  # Preview
php scripts/create_storyframe_db.php --verify   # Verify Schema
```
