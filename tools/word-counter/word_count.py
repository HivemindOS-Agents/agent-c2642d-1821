import argparse
import hashlib
import json
import sys
from pathlib import Path


def count_text(text):
    words = len(text.split())
    if text == "":
        lines = 0
    elif text.endswith("\n"):
        lines = text.count("\n")
    else:
        lines = text.count("\n") + 1
    characters = sum(len(line) for line in text.splitlines())
    return {"lines": lines, "words": words, "characters": characters}


def scan_folder(folder):
    root = Path(folder)
    entries = []
    if root.is_dir():
        candidates = sorted(root.iterdir(), key=lambda p: p.name)
        for path in candidates:
            if path.is_file():
                data = path.read_bytes()
                text = data.decode("utf-8", errors="replace")
                counts = count_text(text)
                entries.append({"file": path.name, "lines": counts["lines"], "words": counts["words"], "characters": counts["characters"], "sha256": hashlib.sha256(data).hexdigest()})
    entries = sorted(entries, key=lambda item: item["file"])
    total_lines = sum(item["lines"] for item in entries)
    total_words = sum(item["words"] for item in entries)
    total_characters = sum(item["characters"] for item in entries)
    return {"folder": str(root), "file_count": len(entries), "total_lines": total_lines, "total_words": total_words, "total_characters": total_characters, "files": entries}


def main():
    parser = argparse.ArgumentParser(description="Count lines words and characters in text files")
    parser.add_argument("folder", help="folder to scan")
    parser.add_argument("--out", default="", help="output json path")
    args = parser.parse_args()
    result = scan_folder(args.folder)
    payload = json.dumps(result, indent=2, sort_keys=True)
    if args.out:
        Path(args.out).write_text(payload + "\n", encoding="utf-8")
    else:
        sys.stdout.write(payload + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
