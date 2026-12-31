import argparse
import heapq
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

def build_tree(frequencies):
    if not frequencies:
        return None

    heap: list[tuple[int, int, int, Node]] = []
    seq = 0

    for byte, freq in frequencies.items():
        node = Node(freq=freq, min_byte=byte, byte=byte)
        heapq.heappush(heap, (freq, byte, seq, node))
        seq += 1

    while len(heap) > 1:
        _, _, _, left = heapq.heappop(heap)
        _, _, _, right = heapq.heappop(heap)
        parent = Node(
            freq = left.freq + right.freq,
            min_byte=min(left.min_byte, right.min_byte),
            left = left,
            right=right
        )
        heapq.heappush(heap, (parent.freq, parent.min_byte, seq, parent))
        seq += 1
    return heap[0][3]

def generate_codes(root: Node | None):
    if root is None:
        return {}

    codes: dict[int, str] = {}

    def dfs(node: Node, prefix: str):
        if node.byte is not None:
            codes[node.byte] = prefix
            return
        if node.left is not None:
            dfs(node.left, prefix + "0")
        if node.right is not None:
            dfs(node.right, prefix + "1")
    dfs(root, "")
    return codes

def make_header(frequencies):
    lines = ["HUF1", str(len(frequencies))]
    for byte in sorted(frequencies):
        lines.append(f"{byte} {frequencies[byte]}")
    return ("\n".join(lines) + "\n").encode("ascii")

def pack_bits(data: bytes, codes):
    packed = bytearray()
    acc = 0
    bit_count = 0

    for byte in data:
        for bit in codes[byte]:
            acc = (acc << 1) | (1 if bit == "1" else 0)
            bit_count += 1
            if bit_count == 8:
                packed.append(acc)
                acc = 0
                bit_count = 0
    if bit_count:
        packed.append(acc << (8 - bit_count))

    return bytes(packed)

def compress_bytes(data):
    frequencies = count_frequencies(data)
    header = make_header(frequencies)

    if len(frequencies) <= 1:
        return header

    root = build_tree(frequencies)
    codes = generate_codes(root)
    payload = pack_bits(data, codes)
    return header + payload

def _parse_strict_decimal(raw: bytes, label: str):
    if not raw or not raw.isdigit():
        raise ValueError(f"Invalid {label} in header")
    if len(raw) > 1 and raw.startswith(b"0"):
        raise ValueError(f"Leading zero in {label}")
    return int(raw)

def parse_header(archive: bytes) -> tuple[dict[int, int], int]:
    sig_end = archive.find(b"\n")
    if sig_end == -1 or archive[: sig_end + 1] != b"HUF1\n":
        raise ValueError("Invalid archive signature")

    pos = sig_end + 1
    k_end = archive.find(b"\n", pos)
    if k_end == -1:
        raise ValueError("Missing distinct byte count")
    k = _parse_strict_decimal(archive[pos:k_end], "distinct byte count")
    if k > 256:
        raise ValueError("Distinct byte count out of range")
    pos = k_end + 1

    frequencies: dict[int, int] = {}
    prev_byte = -1

    for _ in range(k):
        line_end = archive.find(b"\n", pos)
        if line_end == -1:
            raise ValueError("Missing frequency table entry")
        line = archive[pos:line_end]
        parts = line.split(b" ")
        if len(parts) != 2:
            raise ValueError("Malformed frequency table entry")

        byte = _parse_strict_decimal(parts[0], "byte value")
        freq = _parse_strict_decimal(parts[1], "frequency")

        if not (0 <= byte <= 255) or byte <= prev_byte or freq <= 0:
            raise ValueError("Invalid frequency table values")

        frequencies[byte] = freq
        prev_byte = byte
        pos = line_end + 1

    return frequencies, pos

def decompress_bytes(archive: bytes) -> bytes:
    frequencies, payload_offset = parse_header(archive)
    payload = archive[payload_offset:]
    total_bytes = sum(frequencies.values())

    if len(frequencies) == 0:
        if payload:
            raise ValueError("Unexpected payload for empty archive")
        return b""

    if len(frequencies) == 1:
        if payload:
            raise ValueError("Unexpected payload for single-byte archive")
        only_byte = next(iter(frequencies))
        return bytes([only_byte]) * total_bytes

    root = build_tree(frequencies)
    if root is None:
        raise ValueError("Failed to rebuild Huffman tree")

    decoded = bytearray()
    current = root

    for byte_val in payload:
        for shift in range(7, -1, -1):
            bit = (byte_val >> shift) & 1
            current = current.right if bit else current.left
            if current is None:
                raise ValueError("Corrupted Huffman tree traversal")
            if current.byte is not None:
                decoded.append(current.byte)
                current = root
                if len(decoded) == total_bytes:
                    return bytes(decoded)

    raise ValueError("Payload ended before all expected bytes were decoded")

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
