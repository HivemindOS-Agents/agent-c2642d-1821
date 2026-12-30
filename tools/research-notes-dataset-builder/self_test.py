"""Self-test: run alone in this folder, no network. Imports the tool and calls its functions."""
import hashlib
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import build_dataset


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def main():
    records = build_dataset.RECORDS
    check(build_dataset.validate_records(records) == [], "embedded records must validate")
    check(len(records) >= 10, "need 10+ rows")
    check(len({r["id"] for r in records}) >= 10, "need 10+ distinct ids")
    check(all(r["source_url"].startswith("https://") for r in records), "every row needs a source URL")
    labels = {r["label"] for r in records}
    check(labels == {"FACT", "DERIVED", "UNKNOWN"}, "all three labels must appear")
    subjects = {r["subject"] for r in records}
    check("Base" in subjects and "harness-hub UltraTerminal" in subjects, "both notes must appear")
    # dedupe is idempotent and sorted
    once = build_dataset.dedupe(records)
    check(build_dataset.dedupe(once) == once, "dedupe must be idempotent")
    # invalid row is caught
    bad = [dict(records[0], label="MAYBE")]
    check(build_dataset.validate_records(bad) != [], "bad label must fail validation")
    bad_url = [dict(records[0], source_url="notaurl")]
    check(build_dataset.validate_records(bad_url) != [], "bad URL must fail validation")
    # Run tool on a data.jsonl file (generated here from the notes) in a temp folder
    with TemporaryDirectory() as tmp:
        data_path = Path(tmp) / "data.jsonl"
        data_path.write_text(build_dataset.to_jsonl(records), encoding="utf-8")
        loaded = build_dataset.load_jsonl(str(data_path))
        check(len(loaded) >= 10 and len({r["id"] for r in loaded}) >= 10, "data.jsonl must have 10+ distinct rows")
        out_jsonl = Path(tmp) / "validated.jsonl"
        out_card = Path(tmp) / "dataset_card.md"
        result = build_dataset.main(["--input", str(data_path), "--out-jsonl", str(out_jsonl), "--out-card", str(out_card)])
        check(result == 0, "main must return 0")
        text = out_jsonl.read_text(encoding="utf-8")
        parsed = [json.loads(line) for line in text.splitlines() if line.strip()]
        check(len(parsed) >= 10, "output JSONL must have 10+ rows")
        check(build_dataset.validate_records(parsed) == [], "output JSONL must validate")
        digest = hashlib.sha256(out_jsonl.read_bytes()).hexdigest()
        info = build_dataset.summary(loaded)
        check(info["sha256"] == digest, "summary SHA-256 must match output bytes")
        card = out_card.read_text(encoding="utf-8")
        check("FACT" in card and "DERIVED" in card and "UNKNOWN" in card, "card must explain labels")
        check(digest in card, "card must carry the JSONL hash")
    # README hash line format; verify equality when host has replaced the zero placeholder
    readme = Path("README.md").read_text(encoding="utf-8")
    match = re.search(r"data\.jsonl SHA-256: 0x([0-9a-f]{64})", readme)
    check(match is not None, "README must contain a data.jsonl SHA-256 line")
    if set(match.group(1)) != {"0"}:
        data_file = Path("data.jsonl")
        check(data_file.exists(), "host data.jsonl must exist when hash is non-zero")
        actual = hashlib.sha256(data_file.read_bytes()).hexdigest()
        check(actual == match.group(1), "README hash must match data.jsonl bytes")
    print("self_test passed: %d rows, counts=%s" % (len(records), build_dataset.counts(records)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
