# Huffman File Compressor

## Authors
- Ameturahman Kemal (UGR/7438/17)
- Biruk Amanuel (UGR/0008/17)

## Overview
A single-file Huffman compressor and decompressor written in Python using the standard library (`argparse`, `heapq`, `pathlib`, `dataclasses`). It implements the `HUF1` archive format with deterministic tie-breaking, MSB-first bit packing, and independent process decompression.

## Files
- `huff.py` — main implementation (tree construction, encoding, decoding, CLI)
- `huff.cmd` — Windows launcher script to run `huff` directly
- `test_huff.py` — automated test suite covering all required test cases
- `report.pdf` — short project report

## How to Run

### Windows (using `huff.cmd`)
From the project folder:

```bat
huff compress notes.txt notes.huf
huff decompress notes.huf restored.txt
```

If PowerShell does not run commands from the current directory without a prefix, use:

```powershell
.\huff compress notes.txt notes.huf
.\huff decompress notes.huf restored.txt
```

### Direct Python fallback
```bash
python huff.py compress notes.txt notes.huf
python huff.py decompress notes.huf restored.txt
```

## Running Tests
```bash
python -m unittest -v test_huff.py
```