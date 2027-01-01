import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HUFF = [sys.executable, str(Path(__file__).with_name("huff.py"))]


def run_huff(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [*HUFF, *args],
        capture_output=True,
        text=True,
        check=False,
    )


class TestHuffmanCLI(unittest.TestCase):
    def _round_trip(self, data: bytes) -> bytes:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "input.bin"
            arc = Path(tmp) / "archive.huf"
            dst = Path(tmp) / "restored.bin"
            src.write_bytes(data)

            c = run_huff("compress", str(src), str(arc))
            self.assertEqual(c.returncode, 0, c.stderr)

            d = run_huff("decompress", str(arc), str(dst))
            self.assertEqual(d.returncode, 0, d.stderr)

            self.assertEqual(dst.read_bytes(), data)
            return arc.read_bytes()

    def test_empty_file(self) -> None:
        archive = self._round_trip(b"")
        self.assertEqual(archive, b"HUF1\n0\n")
        self.assertEqual(len(archive), 7)

    def test_single_repeated_byte(self) -> None:
        archive = self._round_trip(b"A" * 1000)
        self.assertEqual(archive, b"HUF1\n1\n65 1000\n")

    def test_banana(self) -> None:
        archive = self._round_trip(b"BANANA")
        expected = b"HUF1\n3\n65 3\n66 1\n78 2\n\x9b\x00"
        self.assertEqual(archive, expected)

    def test_equal_frequencies_abcd(self) -> None:
        archive = self._round_trip(b"ABCD")
        expected_header = b"HUF1\n4\n65 1\n66 1\n67 1\n68 1\n"
        self.assertTrue(archive.startswith(expected_header))
        self.assertEqual(archive[len(expected_header):], b"\x1b")

    def test_all_binary_bytes(self) -> None:
        self._round_trip(bytes(range(256)))

    def test_repetitive_banana(self) -> None:
        archive = self._round_trip(b"BANANA" * 1000)
        self.assertLess(len(archive), 6000)

    def test_damaged_archives(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = b"HUF1\n3\n65 3\n66 1\n78 2\n\x9b\x00"
            cases = {
                "bad_sig": b"HUF2" + base[4:],
                "missing_entry": b"HUF1\n3\n65 3\n66 1\n\x9b\x00",
                "truncated_payload": base[:-1],
            }
            for name, payload in cases.items():
                arc = Path(tmp) / f"{name}.huf"
                dst = Path(tmp) / f"{name}.out"
                arc.write_bytes(payload)
                res = run_huff("decompress", str(arc), str(dst))
                self.assertNotEqual(res.returncode, 0, f"{name} should fail")


if __name__ == "__main__":
    unittest.main()