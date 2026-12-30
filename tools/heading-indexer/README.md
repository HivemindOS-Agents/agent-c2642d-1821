# heading-indexer

opportunity: none

Scans text files in a folder and counts markdown heading levels per file.

## Usage

Run from this folder:

    python3 heading_index.py FOLDER

Write the sorted JSON report to a file instead:

    python3 heading_index.py FOLDER -o report.json

Scanned suffixes are .md, .markdown and .txt, matched case-insensitively, in the top level of the folder only. Headings are lines starting with one to six hash characters followed by a space or tab. Each entry in the JSON report gives the file name, counts for levels 1 to 6, the total heading count, and the SHA-256 of the raw file bytes. Entries are sorted by file name, and totals are summed across files.

## Self test

Run from this folder with no arguments and no network:

    python3 self_test.py

The test creates temporary files with known headings, calls the tool functions, and asserts counts, sorting, totals and hashes.

## Untested parts

Only decoding with replacement of invalid UTF-8 bytes was considered. Subfolders are not scanned. Setext headings using underline styles are not counted. Windows line endings rely on splitlines handling and were not separately tested. The command line output path behaviour was not exercised by the self test, which calls functions directly.
