# StoryFrame — Source Material Import

This document describes the source material importer used to register manuscripts and audiobooks in StoryFrame.

## 1. Overview
The importer is a Python-based utility that validates project manifests, inspects source files (extracting metadata and calculating checksums), and registers book records in the database.

## 2. Prerequisites
- Python 3.10+
- FFmpeg/FFprobe (available in PATH)
- MySQL Database with `storyframe` schema initialized.
- Root `.env` file with database credentials.
- `ca-certificate.crt` in the root directory for TLS connection.

## 3. Directory Structure
Source files are organized by project slug within the `projects/` directory:

```
projects/
└── {project_slug}/
    ├── project.yaml
    ├── manuscripts/
    │   └── 01-moving-day.md
    └── audio/
        └── 01-moving-day.mp3
```

## 4. Project Manifest (`project.yaml`)
Each project must contain a `project.yaml` file in its root directory.

### Schema
- `manifest_version`: Integer (currently 1).
- `project`:
    - `slug`: Unique project identifier.
    - `name`: Human-readable name.
    - `language`: ISO language code (e.g., 'en').
    - `description`: Optional project description.
- `books`: An ordered list of book entries:
    - `sequence`: Integer sequence number.
    - `slug`: Unique book identifier within the project.
    - `title`: Book title.
    - `manuscript`: Path to manuscript relative to project root.
    - `audio`: Path to audio file relative to project root.

## 5. CLI Usage

The importer is invoked as a Python module:

### Dry Run
Preview changes without modifying the database:
```bash
$env:PYTHONPATH = "src"; python -m storyframe import {project_slug} --dry-run
```

### Normal Import
Register new books and update metadata:
```bash
$env:PYTHONPATH = "src"; python -m storyframe import {project_slug}
```

### Verification
Verify that registered records match the current source files:
```bash
$env:PYTHONPATH = "src"; python -m storyframe import {project_slug} --verify
```

### Project Status / Inventory Report
Display a summary of registered books and production statistics:
```bash
$env:PYTHONPATH = "src"; python -m storyframe status {project_slug}
```

## 6. Metadata and Checksums
- **SHA-256 Checksums:** Calculated for both manuscript and audio files to detect changes.
- **Manuscript Word Count:** Calculated using a deterministic whitespace-based word extraction.
- **Audio Duration:** Extracted in milliseconds using `ffprobe`.
- **Metadata:** Full `ffprobe` output and file statistics are stored in the `metadata_json` column.

## 7. Idempotency and Change Detection
- Repeated imports of unchanged files will not create duplicate records.
- If a source file's checksum has changed, the importer will refuse to update the record and flag it for manual review.
- Project and book slugs are used as stable identifiers.

## 8. Error Handling
- Invalid manifest YAML or missing required fields will abort the import.
- Missing source files or invalid audio files (probed by FFprobe) will be reported as errors.
- Database connection failures or TLS verification issues will abort the process.
