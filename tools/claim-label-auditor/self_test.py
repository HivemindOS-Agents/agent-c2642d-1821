import hashlib
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import claim_audit


def main():
    fixture = "\n".join([
        "# Test note",
        "FACT x402 uses HTTP 402 https://example.org/a",
        "DERIVED volume fell https://example.org/b",
        "FACT x402 uses HTTP 402 https://example.org/a",
        "UNKNOWN future volume https://example.org/c",
        "FACT missing url line",
        "Source without label https://example.org/d",
    ]) + "\n"
    with TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        source = tmp_path / "note.md"
        output = tmp_path / "summary.json"
        source.write_text(fixture, encoding="utf-8")
        result = claim_audit.audit_file(str(source), str(output))
        assert result["total"] == 3, result
        assert result["counts"] == {"FACT": 1, "DERIVED": 1, "UNKNOWN": 1}, result["counts"]
        assert len(result["invalid"]) == 2, result["invalid"]
        labels = [row["label"] for row in result["rows"]]
        assert labels == ["FACT", "DERIVED", "UNKNOWN"], labels
        urls = [row["url"] for row in result["rows"]]
        assert urls == ["https://example.org/a", "https://example.org/b", "https://example.org/c"], urls
        for row in result["rows"]:
            assert row["url"].startswith("http"), row
            assert row["label"] in ("FACT", "DERIVED", "UNKNOWN"), row
        payload = json.dumps(result["rows"], sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        expected_hash = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        assert result["sha256"] == expected_hash, result["sha256"]
        assert len(result["sha256"]) == 64, result["sha256"]
        on_disk = json.loads(output.read_text(encoding="utf-8"))
        assert on_disk["total"] == 3, on_disk
        assert on_disk["sha256"] == expected_hash, on_disk["sha256"]
        rows, invalid = claim_audit.extract_rows(fixture)
        assert len(rows) == 4, rows
        assert claim_audit.dedupe(rows) == claim_audit.dedupe(rows)[:3] or len(claim_audit.dedupe(rows)) == 3
        direct = claim_audit.audit_text(fixture)
        assert direct["total"] == 3, direct
    print("self_test ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
