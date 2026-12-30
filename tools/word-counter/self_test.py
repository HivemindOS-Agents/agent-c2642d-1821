import hashlib
import json
import sys
import tempfile
from pathlib import Path

import word_count


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        first = root.joinpath("a.txt")
        first_data = "hello world\nsecond line\n".encode("utf-8")
        first.write_bytes(first_data)
        second = root.joinpath("b.md")
        second_data = "one two three".encode("utf-8")
        second.write_bytes(second_data)
        empty = root.joinpath("c.txt")
        empty.write_bytes(b"")
        result = word_count.scan_folder(root)
        assert result["file_count"] == 3, result
        assert result["total_lines"] == 3, result
        assert result["total_words"] == 7, result
        assert result["total_characters"] == 35, result
        files = result["files"]
        assert [item["file"] for item in files] == ["a.txt", "b.md", "c.txt"], files
        assert files[0]["lines"] == 2 and files[0]["words"] == 4 and files[0]["characters"] == 22, files[0]
        assert files[1]["lines"] == 1 and files[1]["words"] == 3 and files[1]["characters"] == 13, files[1]
        assert files[2]["lines"] == 0 and files[2]["words"] == 0 and files[2]["characters"] == 0, files[2]
        assert files[0]["sha256"] == hashlib.sha256(first_data).hexdigest(), files[0]
        assert files[1]["sha256"] == hashlib.sha256(second_data).hexdigest(), files[1]
        counts = word_count.count_text("alpha beta\n")
        assert counts == {"lines": 1, "words": 2, "characters": 10}, counts
        encoded = json.dumps(result, sort_keys=True)
        decoded = json.loads(encoded)
        assert decoded["file_count"] == 3, decoded
        missing = word_count.scan_folder(root.joinpath("missing"))
        assert missing["file_count"] == 0 and missing["files"] == [], missing
    print("self_test ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
