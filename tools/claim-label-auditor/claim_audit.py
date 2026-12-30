import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

LABELS = ("FACT", "DERIVED", "UNKNOWN")


def label_pattern():
    return re.compile(r"\b(FACT|DERIVED|UNKNOWN)\b")


def url_pattern():
    q = chr(63)
    return re.compile("https" + q + r"://[^\s\)\]\u0022]+")


def extract_rows(text):
    rows = []
    invalid = []
    label_re = label_pattern()
    url_re = url_pattern()
    for idx, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        label_match = label_re.search(line)
        url_match = url_re.search(line)
        if label_match is not None and url_match is not None:
            rows.append({"label": label_match.group(1), "url": url_match.group(0), "line": idx, "text": stripped})
        elif label_match is not None:
            invalid.append({"line": idx, "text": stripped, "reason": "label without source URL"})
        elif url_match is not None:
            invalid.append({"line": idx, "text": stripped, "reason": "source URL without label"})
    return rows, invalid


def dedupe(rows):
    seen = set()
    out = []
    for row in rows:
        key = (row["label"], row["url"], row["text"])
        if key not in seen:
            seen.add(key)
            out.append(row)
    return out


def canonical_hash(rows):
    payload = json.dumps(rows, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def audit_text(text):
    rows, invalid = extract_rows(text)
    unique = dedupe(rows)
    unique = sorted(unique, key=lambda r: (r["line"], r["label"], r["url"]))
    counts = Counter()
    for row in unique:
        counts[row["label"]] += 1
    summary_counts = {}
    for label in LABELS:
        summary_counts[label] = counts[label]
    return {"rows": unique, "invalid": invalid, "counts": summary_counts, "total": len(unique), "sha256": canonical_hash(unique)}


def audit_file(input_path, output_path):
    text = Path(input_path).read_text(encoding="utf-8")
    result = audit_text(text)
    Path(output_path).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description="Audit claim labels in a markdown file")
    parser.add_argument("input", help="input markdown path")
    parser.add_argument("output", help="output summary JSON path")
    args = parser.parse_args(argv)
    audit_file(args.input, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
