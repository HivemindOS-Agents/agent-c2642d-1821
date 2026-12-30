"""Self-test for build_dataset: runs tool functions on sample and on data.jsonl if present."""
import hashlib
import json
import re
from pathlib import Path
import tempfile

import build_dataset

ZERO_HASH = "0x" + "0" * 64


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def sample_rows():
    rows = []
    for i in range(12):
        rows.append({"id": "listing-%02d" % i, "name": "Listing %d" % i, "source": "https://example.com/listings/%02d" % i, "price": "0.01"})
    rows.append(dict(rows[0]))
    rows.append({"id": "no-source", "name": "Missing source"})
    rows.append({"id": "bad-url", "source": "not-a-url"})
    return rows


def run_sample(tmp):
    inp = Path(tmp) / "sample.jsonl"
    out = Path(tmp) / "out.jsonl"
    inp.write_text("\n".join(json.dumps(r) for r in sample_rows()) + "\n", encoding="utf-8")
    summary = build_dataset.build_dataset(inp, out)
    check(summary["input_rows"] == 15, "input count")
    check(summary["output_rows"] == 12, "dedupe/valid output count")
    check(summary["duplicate_rows"] == 1, "duplicate count")
    check(summary["invalid_rows"] == 2, "invalid count")
    check(summary["distinct_sources"] == 12, "distinct sources")
    data = out.read_bytes()
    check(summary["output_sha256"] == "0x" + hashlib.sha256(data).hexdigest(), "output sha")
    check(summary["input_sha256"] == "0x" + hashlib.sha256(inp.read_bytes()).hexdigest(), "input sha")
    lines = data.decode("utf-8").splitlines()
    check(len(lines) == 12, "output lines")
    for line in lines:
        row = json.loads(line)
        ok, _ = build_dataset.validate_row(row)
        check(ok, "output row validates")
    ok, _ = build_dataset.validate_row({"id": "x"})
    check(not ok, "missing source rejected")
    check(build_dataset.is_http_url("https://a.example/b"), "https url")
    check(not build_dataset.is_http_url("ftp://a.example"), "ftp rejected")


def readme_hash():
    text = Path("README.md").read_text(encoding="utf-8")
    match = re.search(r"data\.jsonl SHA-256: (0x[0-9a-fA-F]{64})", text)
    check(match is not None, "README hash line present")
    return match.group(1).lower()


def run_bundled(tmp):
    bundled = Path("data.jsonl")
    if not bundled.exists():
        return "skipped (data.jsonl not bundled)"
    out = Path(tmp) / "bundled_out.jsonl"
    summary = build_dataset.build_dataset(bundled, out)
    check(summary["output_rows"] >= 10, "bundled >=10 distinct rows")
    sources = set()
    seen = set()
    for line in out.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        src = build_dataset.source_url(row)
        check(build_dataset.is_http_url(src), "bundled row has source URL")
        key = build_dataset.dedupe_key(row)
        check(key not in seen, "bundled rows distinct")
        seen.add(key)
        sources.add(src)
    check(len(seen) >= 10 and len(sources) >= 10, "bundled distinct sourced rows")
    expected = readme_hash()
    actual = "0x" + hashlib.sha256(bundled.read_bytes()).hexdigest()
    if expected != ZERO_HASH:
        check(actual == expected, "data.jsonl bytes match README hash")
    return "checked %d bundled rows" % len(seen)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        run_sample(tmp)
        info = run_bundled(tmp)
    print("self_test passed:", info)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
