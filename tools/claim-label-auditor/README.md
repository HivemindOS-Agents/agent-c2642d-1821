# claim-label-auditor

opportunity: none

Scans a markdown file for lines that carry a FACT, DERIVED or UNKNOWN label together with an http source URL, validates those rows, dedupes them by label plus URL plus line text, and writes a summary JSON file with label counts, invalid lines and a SHA-256 hash of the canonical rows.

## Usage

Run from this folder with Python 3:

    python3 claim_audit.py INPUT.md OUTPUT.json

INPUT.md is a markdown note. OUTPUT.json receives counts for FACT, DERIVED and UNKNOWN, total unique rows, invalid lines with reasons, the unique rows sorted by line number, and sha256.

The hash is the SHA-256 of the canonical JSON encoding of the sorted unique rows, using sorted keys and compact separators.

## Self test

Run from this folder with Python 3:

    python3 self_test.py

The test creates a temporary fixture, runs the audit functions, and checks counts, sorting, dedupe, invalid line handling and the hash. It needs no network access.

## Untested parts

- Real research notes in other formats remain untested. Lines that split a label and its URL across two lines are not joined.
- Labels in different cases are not recognised.
- URLs inside markdown link syntax are captured up to whitespace or a closing bracket, and trailing punctuation handling remains untested on unusual notes.
- Large files are read fully into memory, so very large notes remain untested.
