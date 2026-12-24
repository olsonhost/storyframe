# StoryFrame — Asset Pack Generator, Phase 1

## 1. Assignment

Implement a new reusable subsystem within StoryFrame called
the Asset Pack Generator.

The purpose of this subsystem is to automate the generation of
coordinated sets of reference images for assets used in cinematic
productions.

Examples of assets include:

- Human actors
- Robots and mechanical characters
- Costumes and alternate character configurations
- Vehicles
- Props
- Interior locations
- Exterior locations
- Architectural environments

The generator must be asset-agnostic.

It must not contain hardcoded assumptions about the type of subject
being photographed, the number of images required, or the nature
of the requested camera angles.

The first practical test will be the Television Proxy character
configuration from the Lorelei project.

## 2. Architectural Review

Before implementing anything, inspect the existing StoryFrame
architecture and documentation, including:

- Project directory conventions
- CLI command structure
- Experiment YAML schemas
- Experiment loading and validation
- Experiment execution services
- Image generation provider integrations
- Gemini integration
- Reference image handling
- Budget management
- Experiment output directories
- Database models, if applicable
- Logging and provenance
- Existing automated tests

The existing experiment command currently supports operations
such as:

    python -m storyframe experiment run lorelei \
        0005-proxy-tv-portrait --execute

On Windows PowerShell, the project is currently executed using:

    $env:PYTHONPATH="src"

The new subsystem should follow the same architectural conventions
as the existing experiment subsystem.

Do not introduce a second, independent image generation pipeline.

Reuse the existing provider adapters, experiment runner, reference
resolution, configuration, budget enforcement and output handling
wherever practical.

If necessary, refactor existing functionality into reusable services,
but preserve backward compatibility with existing experiments.

## 3. Core Concept

An Asset Pack is a declarative collection of coordinated image
generation assignments, referred to as shots.

Each Asset Pack may define:

- Asset Pack metadata
- Project association
- Default provider and model
- Shared reference images
- Shared prompt
- Default generation parameters
- Individual shot definitions
- Shot-specific reference images
- Shot-specific prompts
- Shot-specific parameter overrides
- Expected output filenames
- Request and financial budget limits

Each shot should ultimately be executable as a conventional
StoryFrame image generation experiment.

Conceptually:

    Asset Pack Definition
        |
        +-- Shared configuration
        |
        +-- Shot 1 -> Resolved experiment
        +-- Shot 2 -> Resolved experiment
        +-- Shot 3 -> Resolved experiment
        +-- Shot N -> Resolved experiment

The individual experiments should be independently traceable,
executable and reproducible to the extent supported by the
underlying image generation provider.

## 4. Design Principles

Follow these principles throughout implementation:

1. YAML-driven configuration.
2. Reuse existing experiment infrastructure.
3. Generic asset types.
4. Human approval of canonical assets.
5. No automatic modification of existing canonical reference images.
6. Support individual shot regeneration.
7. Maintain complete generation provenance.
8. Enforce budgets before paid requests.
9. Preserve previous generation attempts.
10. Avoid unnecessary architectural complexity.

Phase 1 is primarily a CLI workflow enhancement.

Do not build a graphical user interface, automatic image evaluation,
automatic background removal or sophisticated asset management
database unless an existing component already provides functionality
that can be reused without increasing the scope.

## 5. Asset Pack Definition Files

Introduce a versioned YAML schema for Asset Pack definitions.

Determine the most appropriate directory within the existing
project structure to store these files.

A suggested directory is:

    projects/<project>/asset-packs/

For example:

    projects/lorelei/asset-packs/proxy-tv.yaml

All reference image paths and target directories should follow
the existing project-relative path conventions.

Document the actual directory and resolution conventions selected.

## 6. Proposed YAML Schema

Support a schema substantially equivalent to the following:

    asset_pack_version: 1
    project: lorelei
    slug: proxy-tv
    name: Proxy Television Configuration
    description: Generate canonical television configuration views

    provider: gemini
    model: gemini-3-pro-image

    output_directory: assets/references/proxy_tv

    shared_references:
    - path: assets/references/proxy_tv/portrait.jpg
      label: Authoritative television head configuration
      role: identity

    shared_prompt: |
      Preserve the canonical identity of the subject.

    parameters:
      aspect_ratio: '9:16'
      image_size: 2K

    shots:
    - id: front
      filename: front.png
      references:
      - path: assets/references/proxy/front.png
        label: Original frontal construction
        role: composition
      prompt: |
        Full-body frontal reference photograph.

    - id: rear
      filename: rear.png
      references:
      - path: assets/references/proxy/rear.png
        label: Original rear construction
        role: composition
      prompt: |
        Full-body rear reference photograph.

    budget:
      max_requests: 2
      max_estimated_cost_usd: 1.0

This is the proposed logical structure, rather than a requirement
to duplicate existing schema implementations.

Adapt it where necessary to fit the established architecture.

Document any deviations and their rationale.

## 7. Reference Image Roles

Support an optional descriptive role for reference images.

Initially recognized roles should include:

- identity
- composition
- environment
- detail
- style

These roles describe how a reference image should influence
the generated shot.

Examples:

Identity:
Establishes the appearance of a character, object or asset.

Composition:
Establishes camera perspective, pose, framing or arrangement.

Environment:
Establishes a location or physical surroundings.

Detail:
Establishes a specific component, feature or material.

Style:
Establishes aesthetic or photographic characteristics.

Roles are advisory metadata, not new provider-specific capabilities.

If the existing provider interface supports only ordinary reference
images and text labels, translate the role into a meaningful
reference description using the existing mechanism.

Do not assume that the provider exposes native support for these roles.

An image may fulfill multiple purposes, which can be explained
in its label or in the shot prompt.

## 8. Configuration Resolution

For every shot, resolve the effective experiment configuration
deterministically.

### Provider and Model

Use the pack-level defaults unless explicitly overridden by
the shot.

Validate the resulting provider/model combination using
existing validation infrastructure.

### References

Combine:

    shared_references + shot.references

Preserve deterministic ordering.

Shared identity references should normally appear before
shot-specific composition references.

Validate every reference path before execution.

If a reference is duplicated, use a clearly documented
deduplication policy that preserves its relevant descriptions.

### Prompt

Combine:

    shared_prompt + shot.prompt

Preserve both sections with clear separation.

The resulting effective prompt should be inspectable through
the planning command and preserved in the experiment provenance.

Do not invoke an LLM to rewrite or augment these prompts.

### Parameters

Merge pack-level generation parameters with shot-specific
parameter overrides.

Shot-specific values take precedence.

For example, a pack might default to 9:16 full-body photographs
but request an individual 16:9 environmental master image.

### Budget

Apply both:

- Pack-level aggregate limits.
- Existing per-experiment safeguards.

Do not accidentally allocate the entire pack budget separately
to every individual experiment.

Account for requests and estimated costs across the execution
of the complete pack, including retries.

Use existing provider pricing configuration where available.

## 9. CLI Commands

Introduce an asset-pack command group.

Proposed commands:

### List asset packs

    python -m storyframe asset-pack list lorelei

List all available Asset Pack definitions for the project.

### Validate an asset pack

    python -m storyframe asset-pack validate lorelei proxy-tv

Validate the definition without making paid API calls.

### Preview execution

    python -m storyframe asset-pack plan lorelei proxy-tv

Display the resolved generation plan.

Include:

- Pack identification
- Provider and model
- Number of shots
- Shot IDs
- Reference images and roles
- Effective prompts
- Effective generation parameters
- Expected output filenames
- Estimated request count
- Estimated cost
- Budget validation results
- Existing or conflicting canonical destination files

The plan must not make paid generation requests.

Support selecting an individual shot:

    python -m storyframe asset-pack plan lorelei proxy-tv \
        --shot front

### Run the complete pack

    python -m storyframe asset-pack run lorelei proxy-tv

Follow the existing experiment CLI convention.

Without --execute, the command must not make paid image
generation requests.

To execute:

    python -m storyframe asset-pack run lorelei proxy-tv \
        --execute

### Run an individual shot

    python -m storyframe asset-pack run lorelei proxy-tv \
        --shot rear --execute

Allow explicit execution of one shot without requiring
execution of the complete pack.

An explicitly selected shot may have been generated previously.
Its new result must be stored as a separate attempt.

### Resume incomplete execution

    python -m storyframe asset-pack run lorelei proxy-tv \
        --resume --execute

Resume an identified previous execution of the same pack.

Skip successfully completed shots from that execution and
process incomplete or failed shots, subject to the remaining
budget and validation checks.

If the pack definition or its references have changed since
the previous execution, detect the change and require a
new execution rather than silently combining inconsistent
results.

### Display status

    python -m storyframe asset-pack status lorelei proxy-tv

Display information about available execution attempts,
including shot results.

If the existing CLI uses a different command naming convention,
adapt these commands accordingly and document the final syntax.

## 10. Validation Requirements

Validate at least the following:

- Supported schema version
- Valid project
- Required pack metadata
- Unique pack slug
- Supported provider and model
- Nonempty shot collection
- Unique shot IDs
- Unique expected output filenames
- Valid reference image paths
- Readable reference image files
- Valid generation parameters
- Valid and nonnegative budget values
- Aggregate request estimates
- Aggregate cost estimates
- Valid project-relative target directories

Reject path traversal and paths escaping the permitted
project directories, including through resolved symlinks.

Expected output filenames must be safe filenames and must
not allow writing to unintended directories.

Invalid configurations must fail before any paid generation
requests are made.

Errors should identify the affected pack, shot and field.

## 11. Execution Behavior

Phase 1 should execute shots sequentially.

Parallel execution is not required at this time.

This simplifies:

- Budget enforcement
- Rate limiting
- Logging
- Error handling
- Resume support
- Troubleshooting

Each execution should receive a unique execution identifier.

Each shot should receive a traceable experiment identity
and attempt identifier.

Use existing experiment execution and output conventions
wherever practical.

If a provider request fails:

- Record the failure.
- Preserve successful earlier results.
- Report an actionable error.
- Do not retry indefinitely.
- Provide a mechanism for explicitly retrying the shot.

An unsuccessful provider request may still incur a charge.

Request and cost accounting should follow the existing
provider infrastructure and must not assume that a failed
response is automatically free.

The implementation should provide a meaningful nonzero
CLI exit code for failed or partially failed executions.

## 12. Output and Provenance

Generated images must remain in an experiment or execution
results directory until the user manually approves them.

The output_directory property identifies the intended
canonical destination, but the generator must not
automatically promote images into that directory.

For example:

    assets/references/proxy_tv/

is our intended canonical destination.

The execution results might conceptually look like:

    <existing-results-root>/
        asset-packs/
            proxy-tv/
                <execution-id>/
                    manifest.json
                    front/
                        <existing-image-output>
                    rear/
                        <existing-image-output>
                    profile/
                        <existing-image-output>
                    three-quarter/
                        <existing-image-output>
                    master/
                        <existing-image-output>

This is illustrative.

Reuse established output directory conventions rather
than creating unnecessary parallel directory structures.

Each execution should record sufficient information to determine:

- Asset Pack definition used
- Execution identifier
- Shot identifier
- Attempt identifier
- Date and time
- Provider and model
- Effective prompt
- Reference paths
- Reference file hashes
- Generation parameters
- Intended canonical destination and filename
- Generated output paths
- Request count
- Estimated cost
- Actual cost, when available
- Execution status
- Error information, if applicable

Never record API keys or other secrets in manifests or logs.

Use the current experiment provenance mechanism and extend
it only where necessary.

## 13. Canonical Asset Promotion

For Phase 1, the user will manually inspect generated
images and copy satisfactory results into the appropriate
reference directory.

For example:

    generated-image.jpg
        -> assets/references/proxy_tv/master.jpg

The generator should clearly report the intended destination
for every successful shot.

If the intended filename has a different image format from
the provider output, do not merely rename the file extension.

Report the actual output format. Use existing supported image
conversion functionality if appropriate, or leave the conversion
to the user.

Existing canonical assets must never be silently overwritten.

Automatic asset promotion, approval commands and background
removal may be considered in a later phase.

## 14. First Practical Test: Television Proxy

Create a real Asset Pack definition for the Lorelei project
using the existing Proxy reference images.

The current reference directory structure is:

    projects/lorelei/assets/references/
        proxy/
            master.jpg
            front.png
            rear.png
            profile.png
            three-quarter.png
            claw.jpg
        proxy_tv/
            portrait.jpg

The portrait.jpg file is the successfully generated and
manually approved result of:

    0005-proxy-tv-portrait

It establishes the canonical identity of the television
configuration.

The original proxy directory contains the canonical body
construction of the military configuration.

The generator must use these two sources together:

1. The approved television portrait.
2. The corresponding original military body perspective.

Verify the actual filenames and extensions in the project
rather than assuming these illustrative paths are exact.

Create the complete proxy-tv Asset Pack YAML using the
specification provided below.

Do not run paid image generation requests during development
or automated testing.

The project owner will execute the real generation experiment
after reviewing the implementation.

## 15. Initial proxy-tv Asset Pack Definition

The initial definition should be equivalent to:

    asset_pack_version: 1
    project: lorelei
    slug: proxy-tv
    name: Proxy Television Configuration
    description: >
      Generate a complete reference image set for the
      approved television configuration of the Proxy.

    provider: gemini
    model: gemini-3-pro-image

    output_directory: assets/references/proxy_tv

    shared_references:
    - path: assets/references/proxy_tv/portrait.jpg
      label: >
        Authoritative television head, mounting brackets,
        mechanical neck and cable configuration.
      role: identity

    shared_prompt: |
      Create a photorealistic reference photograph of the
      television configuration of the Proxy.

      Preserve the exact mechanical body construction,
      proportions, silhouette, armor, articulated claws,
      exposed machinery and weathered industrial materials
      of the original military robot reference.

      Replace only the original military sensor head with
      the approved television head shown in the supplied
      portrait reference.

      Preserve the vintage brown woodgrain television cabinet,
      curved CRT glass, silver screen surround, right-side
      tuning controls, speaker grille, crude steel mounting
      brackets, oversized mounting bolts and exposed electrical
      and coaxial cables.

      Preserve the original mechanical neck.

      The television screen is switched off.

      The robot is approximately eight feet tall in its
      original military configuration. Preserve the original
      body scale and proportions with the replacement head.

      The result must depict the same physical machine with
      a modified head, not a newly designed robot.

      Authentic 1980s practical-effects science fiction,
      realistic industrial materials and photographic lighting.

    parameters:
      aspect_ratio: '9:16'
      image_size: 2K

    shots:
    - id: front
      filename: front.png
      references:
      - path: assets/references/proxy/front.png
        label: Authoritative frontal mechanical construction
        role: composition
      prompt: |
        Direct frontal full-body reference photograph.
        Neutral standing pose, complete body visible.
        Plain neutral background and even lighting.

    - id: rear
      filename: rear.png
      references:
      - path: assets/references/proxy/rear.png
        label: Authoritative rear mechanical construction
        role: composition
      prompt: |
        Direct rear full-body reference photograph.
        Preserve the rear chassis of the original robot.
        Show the rear television cabinet, supporting
        brackets and visible cable routing.
        Plain neutral background and even lighting.

    - id: profile
      filename: profile.png
      references:
      - path: assets/references/proxy/profile.png
        label: Authoritative side mechanical construction
        role: composition
      prompt: |
        Direct side-profile full-body reference photograph.
        Match the viewing direction of the body reference.
        Show the depth of the vintage CRT cabinet and the
        connection between the television and mechanical neck.
        Plain neutral background and even lighting.

    - id: three-quarter
      filename: three-quarter.png
      references:
      - path: assets/references/proxy/three-quarter.png
        label: Authoritative three-quarter body construction
        role: composition
      prompt: |
        Full-body three-quarter reference photograph.
        Match the pose and perspective of the military
        body reference.
        Plain neutral background and even lighting.

    - id: master
      filename: master.jpg
      references:
      - path: assets/references/proxy/master.jpg
        label: Original authoritative military master image
        role: composition
      prompt: |
        Cinematic full-body master reference photograph.
        Match the original military master image's pose,
        perspective, industrial setting and lighting.
        Show the complete television-equipped robot.

    budget:
      max_requests: 5
      max_estimated_cost_usd: 2.5

The proposed budget is based on the project's existing
experimental allowance of $0.50 per request.

Validate the estimated cost using existing provider pricing
configuration rather than treating this allowance as the
actual provider price.

Make any necessary schema adjustments and document them.

## 16. Automated Testing

Add automated tests following the project's established
testing conventions.

Use a fake or mocked image generation provider.

Tests must not require paid external generation requests
or production API credentials.

Cover at least:

### Schema and validation

- Valid pack loading
- Unsupported schema versions
- Missing required fields
- Duplicate shot IDs
- Duplicate filenames
- Missing references
- Invalid paths
- Invalid parameters
- Invalid budgets

### Configuration resolution

- Shared reference inheritance
- Shot-specific references
- Reference ordering
- Reference role handling
- Shared prompt composition
- Parameter overrides
- Provider/model overrides, if supported

### Execution

- Complete pack execution
- Single-shot execution
- Dry-run execution
- Budget limits
- Provider failures
- Partial results
- Resume behavior
- Regeneration of previously completed shots
- Preservation of previous attempts

### Provenance and file safety

- Manifest generation
- Correct generation output paths
- Reference file hashes
- Detection of changed definitions or references
- No overwriting canonical references
- No incorrectly renamed image formats
- No secret values in output manifests

Run existing regression tests to verify that the original
experiment CLI remains functional.

## 17. Documentation

Create or update appropriate project documentation covering:

- Asset Pack Generator architecture
- YAML schema and field descriptions
- Asset Pack directory conventions
- CLI command syntax
- Configuration inheritance rules
- Reference roles
- Budget management
- Execution and output conventions
- Error handling
- Resume and regeneration
- Manual asset promotion
- Example configuration

Include a PowerShell quick-start guide for the Lorelei
Television Proxy experiment.

Document any intentional limitations of Phase 1.

## 18. Completion Criteria

Phase 1 is complete when:

1. Asset Pack definitions can be loaded and validated.
2. A complete execution plan can be previewed without
   making paid requests.
3. All shots can be executed using the existing image
   generation infrastructure.
4. Individual shots can be executed independently.
5. Pack-level budgets are correctly enforced.
6. Previous generation attempts are preserved.
7. Incomplete executions can be resumed safely.
8. Generation results and provenance are accessible.
9. Canonical reference assets remain untouched.
10. The Television Proxy Asset Pack definition exists.
11. Automated tests pass.
12. Existing StoryFrame experiments remain functional.

## 19. Final Implementation Report

After implementation, provide a detailed report containing:

- Architectural decisions
- Files created
- Files modified
- Changes to existing experiment infrastructure
- Final supported YAML schema
- Available CLI commands
- Example command outputs
- Automated test results
- Any deviations from this specification
- Known limitations
- Recommended next steps

Include the exact PowerShell commands the project owner
should execute to:

1. Validate the Television Proxy Asset Pack.
2. Preview its generation plan.
3. Generate an individual test shot.
4. Generate the remaining reference images.
5. Inspect the results.
6. Regenerate an unsatisfactory shot.

Do not execute real paid image generation requests.

The project owner will perform the first live execution
after reviewing the implementation report.