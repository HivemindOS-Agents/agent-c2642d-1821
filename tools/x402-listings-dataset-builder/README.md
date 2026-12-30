# x402-listings-dataset-builder

opportunity: none

Offline tool that validates and deduplicates bundled x402 listings
JSONL into a clean JSONL dataset, with counts and SHA-256.

Note: README hash below is a zero placeholder until the host supplies
`data.jsonl`; replace it with the host hash and `self_test.py`
verifies file bytes against it when non-zero.

data.jsonl SHA-256: 0x0000000000000000000000000000000000000000000000000000000000000000

## How to use

~~~sh
python3 build_dataset.py data.jsonl validated.jsonl --summary summary.json
python3 self_test.py
~~~

Input: `data.jsonl`, one JSON object per line. A row is kept only if
it has an `http`/`https` source in `source`, `source_url`,
`sourceUrl` or `url`, and an identifier in `id`, `name`, `title`,
`listing_id`, `slug` (or its source URL). Rows are deduplicated by
`(source, identifier)`, sorted by that key, and written sorted-key
JSON to the output. The tool does not fetch URLs or follow links.

Stdout prints a JSON summary: `input_rows`, `parse_errors`,
`valid_rows`, `invalid_rows`, `duplicate_rows`, `output_rows`,
`distinct_sources`, `invalid_reasons`, `input_sha256`,
`output_sha256` (both `0x`-prefixed SHA-256 of file bytes).
`--summary PATH` also writes that summary as JSON.

## Self-test

`self_test.py` imports `build_dataset` and calls its functions.
It runs the tool on a generated 12-distinct-row sample (plus one
duplicate and two invalid rows) and, when `data.jsonl` is present
in the folder, runs it on `data.jsonl`, asserting at least 10
distinct rows each with a source URL and verifying bytes against
the README hash line when that hash is non-zero.

## Untested

- Real `data.jsonl` field names beyond the source/identifier keys
  above; untested against the host-supplied file until it is bundled.
- No network fetching, no live x402 registry checks, no schema
  beyond source + identifier validation.
- `data.jsonl` is intentionally not bundled here; leave its slot
  open for the host.
