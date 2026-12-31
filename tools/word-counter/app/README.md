# Word Counter App

Static browser page that mirrors the checked Python tool in `../word_count.py`. It does not import or edit that tool.

## Use

Open `index.html` in any browser from this folder (double-click or serve the folder locally). Paste or type text, drop files onto the drop zone, or use the file picker. The table shows lines, words and characters per file, sorted by name, with totals at the bottom.

Counting mirrors `count_text` in `word_count.py`: words are whitespace-split tokens; lines count newline-terminated lines with a final partial line counted as one, and empty text has 0 lines; characters are the sum of line lengths excluding line-break characters. The app does not compute SHA-256, scan folders, or read files outside the browser.

## Untested

- Rendering and interaction in a real browser, including drag-and-drop, file picker, and large files.
- Exact parity for exotic Unicode line boundaries, where Python `splitlines` and the JavaScript split on CR/LF may differ.
- Binary or non UTF-8 files: the browser reads them as text, unlike the Python tool which hashes bytes and decodes with replacement.
