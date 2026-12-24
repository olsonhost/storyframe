# Asset Pack Generator — Phase 1.1 Status Bug Fix

The first live test of the Asset Pack Generator was
successful, including single-shot generation and resume.

The following commands were executed:

    python -m storyframe asset-pack run lorelei proxy-tv
        --shot front --execute

    python -m storyframe asset-pack run lorelei proxy-tv
        --execute --resume

Execution ID:

    exec-proxy-tv-1798129056

All five shots completed successfully:

    front         Job ID 34
    rear          Job ID 35
    profile       Job ID 36
    three-quarter Job ID 37
    master        Job ID 38

The resume functionality correctly identified the existing
execution, skipped the completed frontal shot, and generated
the remaining four shots.

However, the following command:

    python -m storyframe asset-pack status lorelei proxy-tv

Incorrectly reports:

    No previous execution attempts found.

## Assignment

1. Investigate the discrepancy between execution discovery
   in the resume functionality and the status command.

2. Identify and document the root cause.

3. Fix the status command so that existing Asset Pack
   executions and associated shot attempts are correctly
   discovered and displayed.

4. Where practical, consolidate execution discovery into
   a shared service to avoid divergent behavior between
   resume and status.

5. Display the following information when available:

    - Execution ID
    - Execution status
    - Completed shots versus total shots
    - Individual shot status
    - Experiment job IDs
    - Attempt numbers
    - Generated output paths
    - Estimated and actual costs
    - Execution timestamps

6. Ensure status is read-only and does not make external
   image generation requests.

7. Preserve all existing execution records and generated
   images.

8. Do not require regeneration of the Television Proxy
   reference images.

9. Add a regression test covering this exact workflow:

    - Execute one shot using a mocked provider.
    - Resume the execution.
    - Complete the remaining shots.
    - Query status.
    - Verify that all shots appear as successful under
      the same execution ID.

10. Run the existing automated regression tests.

Report the root cause, changes made, test results,
and the corrected status command output for proxy-tv.

Do not execute any paid image generation requests.