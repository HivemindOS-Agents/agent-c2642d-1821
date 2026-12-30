import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

HEADING_RE = re.compile(r'^(#{1,6})[ \t]+')
TEXT_SUFFIXES = ('.md', '.markdown', '.txt')


def count_headings(text):
    counts = Counter()
    for line in text.splitlines():
        match = HEADING_RE.match(line)
        if match:
            counts[len(match.group(1))] += 1
    result = {}
    for level in range(1, 7):
        result[str(level)] = counts.get(level, 0)
    return result


def scan_file(path):
    data = Path(path).read_bytes()
    text = data.decode('utf-8', errors='replace')
    return {
        'path': Path(path).name,
        'counts': count_headings(text),
        'total': sum(count_headings(text).values()),
        'sha256': hashlib.sha256(data).hexdigest(),
    }


def scan_folder(folder):
    root = Path(folder)
    entries = []
    for path in sorted(root.iterdir(), key=lambda item: item.name):
        if path.is_file() and path.suffix.lower() in TEXT_SUFFIXES:
            entries.append(scan_file(path))
    entries.sort(key=lambda item: item['path'])
    return entries


def build_report(folder):
    entries = scan_folder(folder)
    totals = Counter()
    for entry in entries:
        for level, value in entry['counts'].items():
            totals[level] += value
    return {
        'folder': str(folder),
        'files': entries,
        'totals': {str(level): totals.get(str(level), 0) for level in range(1, 7)},
        'file_count': len(entries),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description='Count markdown heading levels per text file')
    parser.add_argument('folder', help='Folder to scan')
    parser.add_argument('-o', '--output', default=None, help='Output JSON path, or stdout when omitted')
    args = parser.parse_args(argv)
    report = build_report(args.folder)
    text = json.dumps(report, indent=2, sort_keys=True) + '\n'
    if args.output:
        Path(args.output).write_text(text, encoding='utf-8')
    else:
        sys.stdout.write(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
