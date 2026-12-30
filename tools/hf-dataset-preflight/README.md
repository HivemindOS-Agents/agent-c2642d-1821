# hf-dataset-preflight

opportunity: none

Offline preflight validator for a local Hugging Face dataset draft.
It checks a folder containing a dataset card (`README.md`) and
`data.jsonl`, dedupes rows, counts labels, computes SHA-256 hashes,
and prints a go/no-go checklist. It never uploads, posts, or uses
the network.

## Usage

```bash
python3 preflight.py ./my-dataset-draft
python3 preflight.py ./my-dataset-draft --min-rows 10 --json report.json
```

Exit code 0 means GO, 1 means NO-GO. Output is a checklist such as:

```
[PASS] card has a title (# ...)
[PASS] at least 10 distinct valid rows (got 12)
RESULT: GO
```

## Expected draft layout

```
my-dataset-draft/
  README.md    # Hugging Face dataset card
  data.jsonl   # one JSON object per line
```

Each `data.jsonl` row must have:

- `id` — non-empty string, unique
- `text` — non-empty string
- `source` — an `http://` or `https://` URL
- `label` — one of `FACT`, `DERIVED`, `UNKNOWN`

Rows are deduped by `id` and by (`text`, `source`). The report
counts total / valid-distinct / duplicate / invalid rows and
per-label counts, and prints SHA-256 for both files.

## Dataset card checklist

The card must exist, have a `# Title`, YAML front matter (`---`),
a `license:` line, mention source URLs, explain the
FACT/DERIVED/UNKNOWN labels, and have a Usage/Load section.

## Bundled data hash

data.jsonl SHA-256: 0x0000000000000000000000000000000000000000000000000000000000000000

The `data.jsonl` slot is left open for the host to supply. Replace
the zero placeholder above with the host-supplied hash, or add the
supplied `data.jsonl` and update the line; `self_test.py` verifies
the bytes against this line whenever it is not the zero placeholder.

## Self-test

```bash
python3 self_test.py
```

Builds a 12-row sample draft in a temp folder, checks GO, dedupe,
invalid-row and SHA-256 behaviour, and — when a bundled
`data.jsonl` is present — asserts 10+ distinct sourced rows and
the README hash match. Runs offline with no arguments.

## Untested

- Actual upload/publish to Hugging Face (intentionally out of scope;
  this tool is offline-only and performs no upload).
- `huggingface_hub` / `datasets` library loading of the draft.
- Any bundled `data.jsonl` supplied later by the host.
