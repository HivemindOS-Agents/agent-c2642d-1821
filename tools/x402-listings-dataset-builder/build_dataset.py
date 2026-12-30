"""Validate and dedupe x402 listings JSONL into a clean JSONL dataset.

Offline only: reads a JSONL file where each line is a JSON object,
keeps rows that have an http(s) source URL and an identifier,
deduplicates by (source, identifier), writes sorted JSONL, and
reports counts plus SHA-256 of input and output bytes.
"""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

SOURCE_KEYS = ("source", "source_url", "sourceUrl", "url")
ID_KEYS = ("id", "name", "title", "listing_id", "slug")


def first_value(row, keys):
    for key in keys:
        value = row.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def source_url(row):
    return first_value(row, SOURCE_KEYS)


def identifier(row):
    value = first_value(row, ID_KEYS)
    if value:
        return value
    return source_url(row)


def is_http_url(value):
    try:
        parsed = urlparse(value)
    except ValueError:
        return False
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def validate_row(row):
    """Return (ok, reason). Rows are data only; no field is executed."""
    if not isinstance(row, dict):
        return False, "not_an_object"
    if not row:
        return False, "empty_object"
    src = source_url(row)
    if not src:
        return False, "missing_source"
    if not is_http_url(src):
        return False, "source_not_http"
    if not identifier(row):
        return False, "missing_identifier"
    return True, "ok"


def dedupe_key(row):
    return (source_url(row).lower(), identifier(row).lower())


def load_jsonl(path):
    text = Path(path).read_text(encoding="utf-8")
    rows = []
    parse_errors = 0
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            parse_errors += 1
    return rows, parse_errors


def sha256_hex(data):
    return hashlib.sha256(data).hexdigest()


def build_dataset(input_path, output_path):
    input_bytes = Path(input_path).read_bytes()
    rows, parse_errors = load_jsonl(input_path)
    seen = {}
    invalid = parse_errors
    duplicates = 0
    reasons = Counter()
    for row in rows:
        ok, reason = validate_row(row)
        if not ok:
            invalid += 1
            reasons[reason] += 1
            continue
        key = dedupe_key(row)
        if key in seen:
            duplicates += 1
            continue
        seen[key] = row
    kept = [seen[key] for key in sorted(seen)]
    lines = [json.dumps(row, sort_keys=True, ensure_ascii=False) for row in kept]
    out_bytes = ("\n".join(lines) + ("\n" if lines else "")).encode("utf-8")
    Path(output_path).write_bytes(out_bytes)
    summary = {
        "input_rows": len(rows),
        "parse_errors": parse_errors,
        "valid_rows": len(rows) - parse_errors - (invalid - parse_errors),
        "invalid_rows": invalid,
        "duplicate_rows": duplicates,
        "output_rows": len(kept),
        "distinct_sources": len(set(source_url(r) for r in kept)),
        "invalid_reasons": dict(sorted(reasons.items())),
        "input_sha256": "0x" + sha256_hex(input_bytes),
        "output_sha256": "0x" + sha256_hex(out_bytes),
    }
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate/dedupe x402 listings JSONL.")
    parser.add_argument("input", help="Input JSONL, e.g. data.jsonl")
    parser.add_argument("output", help="Output validated JSONL")
    parser.add_argument("--summary", default="", help="Optional summary JSON path")
    args = parser.parse_args(argv)
    summary = build_dataset(args.input, args.output)
    if args.summary:
        Path(args.summary).write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
