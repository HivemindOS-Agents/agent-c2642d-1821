"""Self-test for hf-dataset-preflight. Runs alone in this folder, no network.

Creates a 12-row sample dataset draft in a temp folder, runs preflight
functions on it, and checks GO/dedupe/label/hash behaviour. If a bundled
data.jsonl is present (host-supplied), also asserts 10+ distinct sourced
rows and verifies its bytes against the README hash line when that line
is not the zero placeholder.
"""
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

import preflight

CARD = """---
license: mit
language: en
---
# Sample dataset

Description of a local draft dataset.

## Source
Every row has a source URL.

## Labels
FACT = directly sourced. DERIVED = computed. UNKNOWN = not confirmed.

## Usage
Load data.jsonl as JSON lines.
"""


def make_rows(n=12):
    rows = []
    labels = ["FACT", "DERIVED", "UNKNOWN"]
    for i in range(1, n + 1):
        rows.append({
            "id": f"row-{i:02d}",
            "text": f"Sample fact number {i} about a public dataset.",
            "source": f"https://example.org/sources/{i}",
            "label": labels[i % 3],
        })
    return rows


def write_draft(folder, rows, card=CARD):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "README.md").write_text(card, encoding="utf-8")
    lines = [json.dumps(r, sort_keys=True) for r in rows]
    (folder / "data.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return folder


def check_hash_line(readme_text, data_bytes):
    m = re.search(r"data\.jsonl SHA-256:\s*0x([0-9a-fA-F]{64})", readme_text)
    assert m, "README must contain 'data.jsonl SHA-256: 0x' + 64 hex digits"
    claimed = m.group(1).lower()
    actual = hashlib.sha256(data_bytes).hexdigest()
    if claimed != "0" * 64:
        assert claimed == actual, "README hash does not match data.jsonl bytes"
    return actual


def main():
    # 1) Sample draft in a temp folder -> GO
    with tempfile.TemporaryDirectory() as tmp:
        draft = write_draft(Path(tmp) / "draft", make_rows(12))
        report = preflight.build_report(draft, min_rows=10)
        assert report["go"], preflight.format_checklist(report)
        assert report["valid_rows"] == 12, report
        assert report["total_rows"] == 12, report
        assert sum(report["label_counts"].values()) == 12, report
        assert report["data_sha256"] == hashlib.sha256((draft / "data.jsonl").read_bytes()).hexdigest()
        assert report["data_sha256"] and len(report["data_sha256"]) == 64
        checklist = preflight.format_checklist(report)
        assert "RESULT: GO" in checklist
        assert f"0x{report['data_sha256']}" in checklist

    # 2) Duplicates and invalid rows -> NO-GO, correctly counted
    with tempfile.TemporaryDirectory() as tmp:
        rows = make_rows(12)
        rows.append(dict(rows[0]))  # duplicate id + text+source
        bad = {"id": "bad-1", "text": "", "source": "not-a-url", "label": "MAYBE"}
        rows.append(bad)
        draft = write_draft(Path(tmp) / "draft2", rows)
        report = preflight.build_report(draft, min_rows=10)
        assert not report["go"]
        assert report["duplicate_rows"] == 1, report
        assert report["invalid_rows"] == 1, report
        assert report["valid_rows"] == 12, report

    # 3) Missing card / too few rows -> NO-GO
    with tempfile.TemporaryDirectory() as tmp:
        draft = write_draft(Path(tmp) / "draft3", make_rows(3), card="# Tiny\n")
        report = preflight.build_report(draft, min_rows=10)
        assert not report["go"]
        assert report["valid_rows"] == 3

    # 4) Bundled data.jsonl (when host supplies it in this folder)
    here = Path(__file__).resolve().parent
    bundled = here / "data.jsonl"
    if bundled.is_file():
        report = preflight.build_report(here, min_rows=10)
        assert report["valid_rows"] >= 10, preflight.format_checklist(report)
        # every valid row carries a source URL (validate_row already enforces it)
        assert report["invalid_rows"] == 0, report["errors"]
        readme_text = (here / "README.md").read_text(encoding="utf-8")
        check_hash_line(readme_text, bundled.read_bytes())
        assert report["data_sha256"] == hashlib.sha256(bundled.read_bytes()).hexdigest()
        print(f"bundled data.jsonl: {report['valid_rows']} distinct sourced rows OK")
    else:
        print("no bundled data.jsonl; sample-draft checks only")

    # 5) README hash-line format is present in this folder
    readme_text = (here / "README.md").read_text(encoding="utf-8")
    assert re.search(r"data\.jsonl SHA-256:\s*0x[0-9a-fA-F]{64}", readme_text), "README hash line missing"
    print("hf-dataset-preflight self-test: all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
