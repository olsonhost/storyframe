# AtomicBASIC Development Contract Fixtures

These files represent the development contracts for the AtomicBASIC proof-of-concept. 
They are static fixtures used to ensure the Roku runtime and the backend agree on the format before a full API and compiler are built.

## Files

* `manifest-v1.json`: Example game manifest.
* `program-v1.json`: Example compiled Game IR (Intermediate Representation).
* `runtime-error-v1.json`: Example standardized runtime error.
* `haunted-door.atomic`: Example AtomicBASIC source code (for contract reference).

## Usage

The Roku runtime can retrieve these files during development to test parsing and VM logic.
These files should be kept synchronized with the equivalent fixtures in the Roku package.
