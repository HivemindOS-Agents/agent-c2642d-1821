import hashlib
import json
import sys
import tempfile
from pathlib import Path

import heading_index


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def run():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        first = root / 'b.md'
        second = root / 'a.txt'
        first_bytes = b'# Title\n\n## Section\n\n### Sub\n\n## Again\n\nplain text\n'
        second_bytes = b'# One\n\n#### Deep\n\n###### Six\n\n# Two\n'
        first.write_bytes(first_bytes)
        second.write_bytes(second_bytes)
        ignored = root / 'ignore.json'
        ignored.write_text('{"x": 1}\n', encoding='utf-8')
        report = heading_index.build_report(root)
        check(report['file_count'] == 2, 'expected two text files')
        check([entry['path'] for entry in report['files']] == ['a.txt', 'b.md'], 'entries must be sorted by name')
        a_entry = report['files'][0]
        b_entry = report['files'][1]
        check(a_entry['counts'] == {'1': 2, '2': 0, '3': 0, '4': 1, '5': 0, '6': 1}, 'a.txt counts wrong')
        check(b_entry['counts'] == {'1': 1, '2': 2, '3': 1, '4': 0, '5': 0, '6': 0}, 'b.md counts wrong')
        check(a_entry['total'] == 4, 'a.txt total wrong')
        check(b_entry['total'] == 4, 'b.md total wrong')
        check(a_entry['sha256'] == hashlib.sha256(second_bytes).hexdigest(), 'a.txt hash wrong')
        check(b_entry['sha256'] == hashlib.sha256(first_bytes).hexdigest(), 'b.md hash wrong')
        check(report['totals'] == {'1': 3, '2': 2, '3': 1, '4': 1, '5': 0, '6': 1}, 'totals wrong')
        encoded = json.dumps(report, sort_keys=True)
        decoded = json.loads(encoded)
        check(decoded['file_count'] == 2, 'json round trip wrong')
        check(heading_index.count_headings('# A\nno heading\n####### seven hashes\n') == {'1': 1, '2': 0, '3': 0, '4': 0, '5': 0, '6': 0}, 'count_headings edge case wrong')
        empty = root / 'empty.md'
        empty.write_bytes(b'')
        empty_entry = heading_index.scan_file(empty)
        check(empty_entry['total'] == 0, 'empty file total wrong')
        check(empty_entry['sha256'] == hashlib.sha256(b'').hexdigest(), 'empty file hash wrong')
    sys.stdout.write('self_test passed\n')
    return 0


if __name__ == '__main__':
    sys.exit(run())
