"""Offline preflight for a local Hugging Face dataset draft.

Validates a folder containing README.md (dataset card) and data.jsonl
(rows with source URLs and FACT/DERIVED/UNKNOWN labels), dedupes rows,
counts labels, computes SHA-256 hashes, and prints a go/no-go checklist.
It never uploads, posts, or accesses the network.
"""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

LABELS = ("FACT", "DERIVED", "UNKNOWN")
REQUIRED_FIELDS = ("id", "text", "source", "label")


def sha256_hex(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    return sha256_hex(Path(path).read_bytes())


def is_http_url(value):
    if not isinstance(value, str) or not value.strip():
        return False
    parsed = urlparse(value.strip())
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def load_rows(path):
    rows = []
    errors = []
    text = Path(path).read_text(encoding="utf-8")
    for lineno, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"line {lineno}: invalid JSON: {exc.msg}")
            continue
        if not isinstance(row, dict):
            errors.append(f"line {lineno}: row is not a JSON object")
            continue
        row = dict(row)
        row["_line"] = lineno
        rows.append(row)
    return rows, errors


def validate_row(row):
    problems = []
    for field in REQUIRED_FIELDS:
        if field not in row:
            problems.append(f"missing {field}")
    if problems:
        return problems
    if not isinstance(row["id"], str) or not row["id"].strip():
        problems.append("id must be a non-empty string")
    if not isinstance(row["text"], str) or not row["text"].strip():
        problems.append("text must be a non-empty string")
    if not is_http_url(row["source"]):
        problems.append("source must be an http(s) URL")
    if row["label"] not in LABELS:
        problems.append("label must be FACT, DERIVED or UNKNOWN")
    return problems


def dedupe(rows):
    seen_ids = {}
    seen_content = {}
    kept = []
    duplicates = []
    for row in rows:
        key_id = str(row.get("id", "")).strip()
        key_content = (str(row.get("text", "")).strip().lower(), str(row.get("source", "")).strip())
        if key_id in seen_ids:
            duplicates.append({"id": key_id, "line": row.get("_line"), "reason": "duplicate id"})
            continue
        if key_content in seen_content:
            duplicates.append({"id": key_id, "line": row.get("_line"), "reason": "duplicate text+source"})
            continue
        seen_ids[key_id] = row
        seen_content[key_content] = row
        kept.append(row)
    return kept, duplicates


def check_card(text):
    checks = []
    checks.append(("README.md exists", True))
    checks.append(("card has a title (# ...)", bool(re.search(r"(?m)^#\s+\S", text))))
    checks.append(("card has YAML front matter (---)", text.lstrip().startswith("---")))
    checks.append(("card states license", bool(re.search(r"(?im)license\s*[:]", text))))
    checks.append(("card mentions source URLs", "source" in text.lower()))
    checks.append(("card explains FACT/DERIVED/UNKNOWN labels", all(x in text for x in LABELS)))
    checks.append(("card has a Usage / Load section", bool(re.search(r"(?im)^#+\s+.*(usage|load|how to use)", text))))
    return checks


def build_report(folder, min_rows=10):
    folder = Path(folder)
    readme_path = folder / "README.md"
    data_path = folder / "data.jsonl"
    checks = []
    report = {
        "folder": str(folder),
        "checks": checks,
        "data_sha256": None,
        "readme_sha256": None,
        "total_rows": 0,
        "valid_rows": 0,
        "duplicate_rows": 0,
        "invalid_rows": 0,
        "label_counts": {label: 0 for label in LABELS},
        "errors": [],
        "duplicates": [],
        "go": False,
    }
    # Card checks
    if readme_path.is_file():
        card_text = readme_path.read_text(encoding="utf-8")
        report["readme_sha256"] = sha256_file(readme_path)
        checks.extend(check_card(card_text))
    else:
        checks.append(("README.md exists", False))
        report["errors"].append("README.md missing")
    # Data checks
    if not data_path.is_file():
        checks.append(("data.jsonl exists", False))
        report["errors"].append("data.jsonl missing")
        return report
    checks.append(("data.jsonl exists", True))
    report["data_sha256"] = sha256_file(data_path)
    rows, parse_errors = load_rows(data_path)
    report["errors"].extend(parse_errors)
    report["total_rows"] = len(rows)
    valid = []
    invalid = 0
    for row in rows:
        problems = validate_row(row)
        if problems:
            invalid += 1
            report["errors"].append(f"line {row['_line']} id={row.get('id')!r}: " + "; ".join(problems))
        else:
            valid.append(row)
    report["invalid_rows"] = invalid
    kept, duplicates = dedupe(valid)
    report["duplicates"] = duplicates
    report["duplicate_rows"] = len(duplicates)
    report["valid_rows"] = len(kept)
    counts = Counter(row["label"] for row in kept)
    report["label_counts"] = {label: int(counts.get(label, 0)) for label in LABELS}
    checks.append(("all rows parse and validate", invalid == 0 and not parse_errors))
    checks.append(("every valid row has an http(s) source URL", invalid == 0))
    checks.append((f"at least {min_rows} distinct valid rows (got {len(kept)})", len(kept) >= min_rows))
    checks.append(("no duplicate ids / text+source", len(duplicates) == 0))
    checks.append(("SHA-256 computed for data.jsonl", bool(report["data_sha256"])))
    report["go"] = all(ok for _, ok in checks)
    return report


def format_checklist(report):
    lines = ["Hugging Face dataset preflight (offline, no upload)", ""]
    for name, ok in report["checks"]:
        lines.append(f"[{'PASS' if ok else 'FAIL'}] {name}")
    lines.append("")
    lines.append(f"Rows: total={report['total_rows']} valid_distinct={report['valid_rows']} duplicates={report['duplicate_rows']} invalid={report['invalid_rows']}")
    lines.append("Labels: " + ", ".join(f"{k}={v}" for k, v in report["label_counts"].items()))
    if report["data_sha256"]:
        lines.append(f"data.jsonl SHA-256: 0x{report['data_sha256']}")
    if report["readme_sha256"]:
        lines.append(f"README.md SHA-256: 0x{report['readme_sha256']}")
    if report["errors"]:
        lines.append("")
        lines.append("Errors:")
        for err in report["errors"][:20]:
            lines.append(f"  - {err}")
    lines.append("")
    lines.append("RESULT: GO" if report["go"] else "RESULT: NO-GO")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Offline preflight for a local HF dataset draft")
    parser.add_argument("folder", nargs="?", default=".", help="folder containing README.md and data.jsonl")
    parser.add_argument("--min-rows", type=int, default=10, help="minimum distinct valid rows for GO")
    parser.add_argument("--json", dest="json_out", default=None, help="optional path to write JSON report")
    args = parser.parse_args(argv)
    report = build_report(args.folder, min_rows=args.min_rows)
    print(format_checklist(report))
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
    return 0 if report["go"] else 1


if __name__ == "__main__":
    sys.exit(main())
