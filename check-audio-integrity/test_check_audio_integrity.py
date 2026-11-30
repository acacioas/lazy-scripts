#!/usr/bin/env python3
"""Self-check: a clean generated mp3 passes, the same mp3 with an embedded PE/ZIP/script gets flagged."""

import importlib.util
import subprocess
import tempfile
from pathlib import Path

spec = importlib.util.spec_from_file_location("check", Path(__file__).parent / "check-audio-integrity.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


# Real header prefixes: zip v2.0 deflate; Mach-O 64-bit arm64 executable.
ZIP_HDR = b"PK\x03\x04\x14\x00\x00\x00\x08\x00"
MACHO_HDR = b"\xcf\xfa\xed\xfe\x0c\x00\x00\x01\x00\x00\x00\x00\x02\x00\x00\x00"
FAT_HDR = b"\xca\xfe\xba\xbe\x00\x00\x00\x02\x01\x00\x00\x07"  # from /bin/ls


def make_mp3(path: Path):
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", "sine=frequency=440:duration=5", "-metadata", "title=Clean",
                    "-c:a", "libmp3lame", "-q:a", "2", str(path)], check=True)


def test_clean_and_infected(tmp: Path):
    clean = tmp / "clean.mp3"
    make_mp3(clean)
    assert check.scan_file(clean) == [], check.scan_file(clean)

    # Minimal fake PE: MZ, e_lfanew at 0x3c -> 0x40, "PE\0\0" at 0x40.
    pe = bytearray(b"MZ" + b"\x00" * 0x3E)
    pe[0x3C:0x40] = (0x40).to_bytes(4, "little")
    pe += b"PE\x00\x00"
    data = clean.read_bytes()
    infected = tmp / "infected.mp3"
    infected.write_bytes(data[:2000] + bytes(pe) + ZIP_HDR + MACHO_HDR + FAT_HDR + b"<SCRIPT>" + data[2000:])
    found = " | ".join(check.scan_file(infected))
    assert all(k in found for k in ["Windows executable (PE)", "ZIP", "Mach-O", "universal", "script"]), found

    # Bare magics without valid headers (what real audio hits by chance) must not trigger.
    lone = tmp / "lone.mp3"
    lone.write_bytes(data[:2000] + b"MZ" + b"PK\x03\x04\xff" + b"\xcf\xfa\xed\xfe\xff" + data[2000:])
    assert check.scan_file(lone) == []


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        test_clean_and_infected(Path(tmp))
    print("OK")
