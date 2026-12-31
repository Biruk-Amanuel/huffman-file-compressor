import argparse
from pathlib import Path
from dataclasses import dataclass

@dataclass
class Node:
    freq: int
    min_byte: int
    byte: int | None = None
    left: "Node | None" = None
    right: "Node | None" = None

def count_frequencies(data):
    frequencies: dict[int, int] = {}
    for byte in data:
        frequencies[byte] = frequencies.get(byte, 0) + 1
    return frequencies

def compress_bytes(data):
    raise NotImplementedError("Implement in later steps")

def decompress_bytes(archive):
    raise NotImplementedError("Implement in later steps")
   

def build_parser():
    parser = argparse.ArgumentParser(description="Huffman File Compressor")
    subparsers = parser.add_subparsers(dest="command", required=True)

    for name in ("compress", "decompress"):
        sub = subparsers.add_parser(name)
        sub.add_argument("input", type=Path)
        sub.add_argument("output", type=Path)
    return parser

def main():
    parser = build_parser()
    args = parser.parse_args()

    source: Path = args.input
    target: Path = args.output

    try:
        if not source.is_file():
            raise ValueError(f"Input file not found: {source}")
        if source.resolve() == target.resolve():
            raise ValueError("Input and output must be different files")
        if target.exists() and source.samefile(target):
            raise ValueError("Input and output must be different files")
        
        data = source.read_bytes()

        if args.command == "compress":
                archive = compress_bytes(data)
                target.write_bytes(archive)  
                original_size = len(data)
                archive_size = len(archive)
                print(f"Original size: {original_size} bytes")
                print(f"Archive size: {archive_size} bytes")
                if original_size == 0:
                    print("Space saved: N/A")
                else:
                    saved = 100 * (1 - archive_size / original_size)
                    print(f"Space saved: {saved:.2f}%")
        else:
            restored = decompress_bytes(data)
            target.write_bytes(restored)
            print(f"Restored {len(restored)} bytes")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Error: {exc}\n")
if __name__ == "__main__":
    main()
