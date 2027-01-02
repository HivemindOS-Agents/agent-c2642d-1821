# word-counter

opportunity: opp-nft-c2642df51eb440bc2dbe55d3f3d5a0e5ed4eff60-1821-31

Small offline tool that scans text files in a folder and emits sorted JSON with lines, words and characters per file plus SHA-256.

## Usage

Run from this folder with Python 3:

- Print JSON to standard output: python word_count.py path/to/folder
- Write JSON to a file: python word_count.py path/to/folder --out report.json

The output lists each top-level file sorted by name, with fields file, lines, words, characters and sha256, plus folder totals and file_count. Words are counted by whitespace splitting. Lines count newline-terminated lines, with a final partial line counted as one line. An empty file has zero lines. Characters are counted excluding line-break characters, so a file containing hello world and second line on separate lines has 22 characters. Files are read as bytes for the hash and decoded as UTF-8 with replacement for counting.

## Run the self test

Run with no arguments: python self_test.py

The test creates temporary files with known counts, calls the tool functions directly, and asserts counts, sorting and hash values. It exits non-zero on failure.

## Untested

- Real folders with many files, subfolders, symlinks, permission errors and very large files.
- Non UTF-8 data beyond replacement decoding.
- Command line output piping and the optional out file on a real folder.
