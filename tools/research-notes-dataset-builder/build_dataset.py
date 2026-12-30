"""Convert the two committed research notes (Base, UltraTerminal) into a validated JSONL dataset.

Rows are taken only from earlier committed results: the two note summaries,
their receipt counts, and the 11 source titles/URLs listed with them.
Two UNKNOWN rows state explicitly what those notes did not confirm.
Offline only: no network, no fetching.
"""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

LABELS = ("FACT", "DERIVED", "UNKNOWN")

BASE_NOTE_URL = "https://github.com/HivemindOS-Agents/agent-c2642d-1821/blob/main/research/2026-12-29-base.md"
ULTRA_NOTE_URL = "https://github.com/HivemindOS-Agents/agent-c2642d-1821/blob/main/research/2026-12-30-harness-hub-ultraterminal.md"

RECORDS = [
    {"id": "base-note", "subject": "Base", "claim": "Base is Coinbase's Ethereum Layer 2, built and run by Coinbase, with a single sequencer and Stage 1 rating from L2BEAT according to the pages read. It is worth knowing now because the pages report large value secured, a move from the OP Stack to its own stack in 2026, and no network token, making its centralisation and upgrade risks distinct from Ethereum mainnet.", "label": "DERIVED", "source_url": BASE_NOTE_URL, "source_title": "Research note: Base (2026-12-29)", "receipt_counts": {"fact": 9, "derived": 0, "unknown": 0}},
    {"id": "ultraterminal-note", "subject": "harness-hub UltraTerminal", "claim": "UltraTerminal is a Hugging Face dataset from harness-hub, described as the 2,597 RL tasks behind its harness adapters, covering coding, authorization, knowledge work and business automation as Harbor bundles. harness-hub trains small LoRA adapters, one per model and harness, with reinforcement learning inside the unmodified harness. It is worth knowing as an open source for training and validating agent models in specific harnesses, not as a token or coin.", "label": "DERIVED", "source_url": ULTRA_NOTE_URL, "source_title": "Research note: harness-hub UltraTerminal (2026-12-30)", "receipt_counts": {"fact": 5, "derived": 1, "unknown": 2}},
    {"id": "base-unknown-tvl", "subject": "Base", "claim": "Exact value-secured figure for Base is not stated numerically in the committed note; only 'large value secured' is reported.", "label": "UNKNOWN", "source_url": BASE_NOTE_URL, "source_title": "Research note: Base (2026-12-29)"},
    {"id": "ultraterminal-unknown-perf", "subject": "harness-hub UltraTerminal", "claim": "Measured performance of the adapters is not stated in the committed note; no benchmark result is confirmed there.", "label": "UNKNOWN", "source_url": ULTRA_NOTE_URL, "source_title": "Research note: harness-hub UltraTerminal (2026-12-30)"},
    {"id": "base-src-1", "subject": "Base", "claim": "Source listed for the Base note: Base: Coinbase's Layer 2 - Everything You Need to Know | CoinPaprika.", "label": "FACT", "source_url": "https://coinpaprika.com/education/base-blockchain-guide", "source_title": "Base: Coinbase's Layer 2 \u2014 Everything You Need to Know | CoinPaprika"},
    {"id": "base-src-2", "subject": "Base", "claim": "Source listed for the Base note: Base L2 Analysis (by Coinbase) - by Michael Nadeau.", "label": "FACT", "source_url": "https://thedefireport.substack.com/p/base-l2-analysis-by-coinbase", "source_title": "Base L2 Analysis (by Coinbase) - by Michael Nadeau"},
    {"id": "base-src-3", "subject": "Base", "claim": "Source listed for the Base note: Base L2 Analysis (by Coinbase) | The DeFi Report.", "label": "FACT", "source_url": "https://thedefireport.io/research/base-l2-analysis-by-coinbase", "source_title": "Base L2 Analysis (by Coinbase) | The DeFi Report | The DeFi Report"},
    {"id": "base-src-4", "subject": "Base", "claim": "Source listed for the Base note: Coinbase Base Review 2026 - Coin Bureau.", "label": "FACT", "source_url": "https://coinbureau.com/review/coinbase-base-review", "source_title": "Coinbase Base Review 2026: Is Base Safe and Worth Using? - Coin Bureau"},
    {"id": "base-src-5", "subject": "Base", "claim": "Source listed for the Base note: Base Review 2026 - 99Bitcoins.", "label": "FACT", "source_url": "https://99bitcoins.com/cryptocurrency/base-review/", "source_title": "Base Review 2026: A Comprehensive Guide to Coinbase's Layer 2"},
    {"id": "base-src-6", "subject": "Base", "claim": "Source listed for the Base note: Coinbase Research & Insights Hub.", "label": "FACT", "source_url": "https://www.coinbase.com/institutional/research-insights/research", "source_title": "Research - Coinbase Research & Insights Hub"},
    {"id": "ultra-src-1", "subject": "harness-hub UltraTerminal", "claim": "Source listed for the UltraTerminal note: harness-hub/UltraTerminal dataset page.", "label": "FACT", "source_url": "https://huggingface.co/datasets/harness-hub/UltraTerminal", "source_title": "harness-hub/UltraTerminal \u00b7 Datasets at Hugging Face"},
    {"id": "ultra-src-2", "subject": "harness-hub UltraTerminal", "claim": "Source listed for the UltraTerminal note: harness-hub organisation page.", "label": "FACT", "source_url": "https://huggingface.co/harness-hub", "source_title": "harness-hub (harness-hub)"},
    {"id": "ultra-src-3", "subject": "harness-hub UltraTerminal", "claim": "Source listed for the UltraTerminal note: UltraTerminal Data Studio viewer.", "label": "FACT", "source_url": "https://huggingface.co/datasets/harness-hub/UltraTerminal/viewer", "source_title": "harness-hub/UltraTerminal \u00b7 Data Studio \u00b7 Datasets at Hugging Face"},
    {"id": "ultra-src-4", "subject": "harness-hub UltraTerminal", "claim": "Source listed for the UltraTerminal note: harness-hub Spaces.", "label": "FACT", "source_url": "https://huggingface.co/harness-hub/spaces", "source_title": "harness-hub (harness-hub) \u2013 Spaces"},
    {"id": "ultra-src-5", "subject": "harness-hub UltraTerminal", "claim": "Source listed for the UltraTerminal note: Hugging Face Datasets index.", "label": "FACT", "source_url": "https://huggingface.co/datasets", "source_title": "Datasets \u2013 Hugging Face"},
]


def _is_url(value):
    try:
        parts = urlparse(value)
    except ValueError:
        return False
    return parts.scheme in ("http", "https") and bool(parts.netloc)


def validate_records(records):
    errors = []
    seen = set()
    for index, row in enumerate(records):
        where = "row %d" % index
        if not isinstance(row, dict):
            errors.append(where + ": not an object")
            continue
        for field in ("id", "subject", "claim", "label", "source_url", "source_title"):
            if not row.get(field):
                errors.append(where + ": missing " + field)
        if row.get("label") not in LABELS:
            errors.append(where + ": bad label")
        if row.get("source_url") and not _is_url(row["source_url"]):
            errors.append(where + ": bad source_url")
        rid = row.get("id")
        if rid in seen:
            errors.append(where + ": duplicate id " + str(rid))
        seen.add(rid)
    return errors


def dedupe(records):
    out = []
    seen = set()
    for row in records:
        key = (row["id"], row["source_url"], row["claim"])
        if key not in seen:
            seen.add(key)
            out.append(row)
    return sorted(out, key=lambda r: r["id"])


def counts(records):
    return dict(Counter(r["label"] for r in records))


def to_jsonl(records):
    return "".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n" for r in dedupe(records))


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def summary(records):
    rows = dedupe(records)
    text = to_jsonl(rows)
    return {"rows": len(rows), "distinct_ids": len({r["id"] for r in rows}), "counts": counts(rows), "subjects": sorted({r["subject"] for r in rows}), "sha256": sha256_text(text)}


def load_jsonl(path):
    records = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            records.append(json.loads(line))
    return records


def build_card(records):
    info = summary(records)
    lines = [
        "---",
        "license: other",
        "task_categories:",
        "- text-classification",
        "language:",
        "- en",
        "---",
        "",
        "# Research Notes Dataset (Base, UltraTerminal)",
        "",
        "Validated JSONL built offline from two committed research notes:",
        "Base (2026-12-29) and harness-hub UltraTerminal (2026-12-30).",
        "",
        "Rows: %d. Label counts: %s. Subjects: %s." % (info["rows"], info["counts"], ", ".join(info["subjects"])),
        "SHA-256 of validated JSONL: 0x" + info["sha256"],
        "",
        "## Labels",
        "- FACT: directly listed source or stated fact in the committed note.",
        "- DERIVED: summary derived from the listed sources.",
        "- UNKNOWN: explicitly not confirmed by the committed note.",
        "",
        "## Fields",
        "id, subject, claim, label, source_url, source_title; note rows also carry receipt_counts.",
        "",
        "## Untested",
        "Source pages were not re-fetched or re-verified by this offline tool; URLs are as listed in the original notes.",
    ]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate research-note rows and emit JSONL + dataset card.")
    parser.add_argument("--input", help="data.jsonl to validate (defaults to embedded note rows)")
    parser.add_argument("--out-jsonl", default="validated.jsonl")
    parser.add_argument("--out-card", default="dataset_card.md")
    args = parser.parse_args(argv)
    records = load_jsonl(args.input) if args.input else list(RECORDS)
    errors = validate_records(records)
    if errors:
        for err in errors:
            print("ERROR: " + err)
        return 1
    text = to_jsonl(records)
    Path(args.out_jsonl).write_text(text, encoding="utf-8")
    Path(args.out_card).write_text(build_card(records), encoding="utf-8")
    print(json.dumps(summary(records), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
