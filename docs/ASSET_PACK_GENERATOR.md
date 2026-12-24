# Asset Pack Generator

The Asset Pack Generator is a subsystem of StoryFrame designed to automate the generation of coordinated sets of reference images (Asset Packs) for cinematic assets.

## Core Concepts

- **Asset Pack**: A declarative collection of coordinated image generation assignments, referred to as shots.
- **Shot**: An individual image generation assignment within an Asset Pack.
- **Shared Configuration**: Common settings (provider, model, prompt, references, parameters) shared across all shots in a pack.
- **Reference Roles**: Advisory metadata describing the purpose of a reference image (identity, composition, environment, detail, style).

## Directory Conventions

Asset Pack definitions are stored as YAML files in:
`projects/<project>/asset-packs/<slug>.yaml`

Example:
`projects/lorelei/asset-packs/proxy-tv.yaml`

Generated images are stored following the existing experiment results convention:
`projects/<project>/experiments/results/<pack_slug>-<shot_id>/job-<job_id>/attempt-<attempt_id>/`

## YAML Schema (Version 1)

```yaml
asset_pack_version: 1
project: <project_slug>
slug: <pack_slug>
name: <human_readable_name>
description: <optional_description>

provider: <provider_name> # e.g., gemini
model: <model_name> # e.g., gemini-3-pro-image

output_directory: <project_relative_path> # Intended canonical destination

shared_references:
  - path: <project_relative_path>
    label: <description>
    role: <role> # identity, composition, environment, detail, style

shared_prompt: |
  <common_prompt_text>

parameters:
  aspect_ratio: <ratio>
  image_size: <size>

shots:
  - id: <shot_id>
    filename: <target_filename>
    references:
      - path: <path>
        label: <label>
        role: <role>
    prompt: |
      <shot_specific_prompt>
    parameters:
      <parameter_overrides>

budget:
  max_requests: <int>
  max_estimated_cost_usd: <decimal>
```

## CLI Commands

### List Asset Packs
```powershell
python -m storyframe asset-pack list <project>
```

### Validate an Asset Pack
```powershell
python -m storyframe asset-pack validate <project> <slug>
```

### Preview Execution Plan
```powershell
python -m storyframe asset-pack plan <project> <slug> [--shot <shot_id>]
```

### Run Asset Pack
```powershell
python -m storyframe asset-pack run <project> <slug> [--execute] [--shot <shot_id>] [--resume]
```
- Without `--execute`, it performs a dry-run (validation and estimation only).
- `--shot` runs only a specific shot.
- `--resume` resumes an incomplete previous execution, skipping successfully completed shots.

### Display Status
```powershell
python -m storyframe asset-pack status <project> <slug>
```

## Reference Roles

Roles are advisory and are translated into the reference image label if not supported natively by the provider:

- **identity**: Establishes the appearance of a character or object.
- **composition**: Establishes camera perspective, pose, or arrangement.
- **environment**: Establishes a location or physical surroundings.
- **detail**: Establishes a specific component or material.
- **style**: Establishes aesthetic or photographic characteristics.

## Budget Management

The generator enforces both pack-level aggregate limits and per-experiment safeguards. Cost and request counts are tracked across the complete pack execution.

## Resume and Regeneration

- **Resume**: Uses the latest execution identifier to identify incomplete shots.
- **Regeneration**: To regenerate a shot, run it specifically using `--shot <shot_id> --execute`. This creates a new attempt for that shot.

## Manual Asset Promotion

For Phase 1, images must be manually promoted to the canonical `output_directory` after inspection. The generator reports the intended destination for every successful shot.

## Example: Lorelei Television Proxy

To generate the Television Proxy reference set:

1. **Validate**:
   ```powershell
   $env:PYTHONPATH="src"; python -m storyframe asset-pack validate lorelei proxy-tv
   ```
2. **Plan**:
   ```powershell
   $env:PYTHONPATH="src"; python -m storyframe asset-pack plan lorelei proxy-tv
   ```
3. **Run a test shot (e.g., front)**:
   ```powershell
   $env:PYTHONPATH="src"; python -m storyframe asset-pack run lorelei proxy-tv --shot front --execute
   ```
4. **Run remaining shots**:
   ```powershell
   $env:PYTHONPATH="src"; python -m storyframe asset-pack run lorelei proxy-tv --execute --resume
   ```
