#!/usr/bin/env python3
"""
check-audio-integrity.py

Scan a folder (recursively) of audio files for signs of hidden malware:
executable/archive/script payloads embedded in the audio data or its tags.
If ClamAV (`clamscan`) is installed, also runs a real antivirus scan.

This is a heuristic, not a guarantee: a clean report means nothing obviously
suspicious was found, not that the files are proven safe.

Usage:
    python check-audio-integrity.py FOLDER
"""

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

AUDIO_EXTS = {".mp3", ".m4a", ".mp4", ".aac", ".flac", ".wav", ".ogg", ".opus", ".wma", ".aiff", ".aif"}

# Signatures long/specific enough that they basically never show up by chance in
# compressed audio. Short ones (bare "MZ") are verified separately below.
SIGNATURES = [
    ("Windows executable (DOS stub)", re.compile(rb"This program cannot be run in DOS mode")),
    ("Linux executable (ELF)", re.compile(rb"\x7fELF[\x01\x02][\x01\x02]\x01")),
    # Bare 4-byte magics hit by chance in real audio, so also require sane header fields.
    # Mach-O: magic + x86/arm cputype + any subtype + filetype 1..11. Each pattern starts
    # with a literal so `re` can use its fast literal scan.
    ("macOS executable (Mach-O)", re.compile(rb"\xcf\xfa\xed\xfe[\x07\x0c]\x00\x00[\x00\x01].{4}[\x01-\x0b]\x00\x00\x00", re.DOTALL)),
    ("macOS executable (Mach-O)", re.compile(rb"\xce\xfa\xed\xfe[\x07\x0c]\x00\x00[\x00\x01].{4}[\x01-\x0b]\x00\x00\x00", re.DOTALL)),
    ("macOS executable (Mach-O)", re.compile(rb"\xfe\xed\xfa[\xce\xcf][\x00\x01]\x00\x00[\x07\x0c].{4}\x00\x00\x00[\x01-\x0b]", re.DOTALL)),
    # Universal binary: magic + 1..5 archs + first arch's cputype. (Java .class has nfat >= 45.)
    ("macOS universal executable", re.compile(rb"\xca\xfe\xba\xbe\x00\x00\x00[\x01-\x05][\x00\x01]\x00\x00[\x07\x0c]")),
    # ZIP: local header + version-needed 1.0/2.0/4.5 + flags + method stored/deflate.
    ("ZIP archive", re.compile(rb"PK\x03\x04[\x0a\x14\x2d]\x00.{2}[\x00\x08]\x00", re.DOTALL)),
    ("RAR archive", re.compile(rb"Rar!\x1a\x07")),
    ("7-Zip archive", re.compile(rb"7z\xbc\xaf\x27\x1c")),
    ("script (/bin/sh)", re.compile(rb"/bin/(?:ba)?sh\b")),
]
# Matched case-insensitively against a lowercased copy (much faster than re.IGNORECASE).
SCRIPT_STRINGS = [b"<script", b"javascript:", b"powershell", b"cmd.exe", b"wscript.shell"]


def find_pe_headers(data: bytes):
    """Real Windows PE files: 'MZ' whose e_lfanew pointer (at +0x3c) lands on 'PE\\0\\0'."""
    for m in re.finditer(rb"MZ", data):
        start = m.start()
        lfanew_pos = start + 0x3C
        if lfanew_pos + 4 > len(data):
            continue
        pe = start + int.from_bytes(data[lfanew_pos:lfanew_pos + 4], "little")
        if data[pe:pe + 4] == b"PE\x00\x00":
            yield start


def scan_file(path: Path):
    """Return a list of 'description @ offset' findings for one file."""
    # ponytail: reads whole file into memory; fine for songs, stream in chunks if scanning multi-GB files.
    data = path.read_bytes()
    findings = [f"Windows executable (PE) @ {off:#x}" for off in find_pe_headers(data)]
    for name, rx in SIGNATURES:
        m = rx.search(data)
        if m:
            findings.append(f"{name} @ {m.start():#x}")
    lowered = data.lower()
    for needle in SCRIPT_STRINGS:
        off = lowered.find(needle)
        if off != -1:
            findings.append(f"script code '{needle.decode()}' @ {off:#x}")
    return findings


def run_clamav(folder: Path):
    """Return {path: virus name} from clamscan, or None if ClamAV isn't installed."""
    if shutil.which("clamscan") is None:
        return None
    result = subprocess.run(["clamscan", "-r", "--infected", "--no-summary", str(folder)],
                            capture_output=True, text=True)
    if result.returncode == 2:
        raise SystemExit(f"Error: clamscan failed:\n{result.stderr}")
    hits = {}
    for line in result.stdout.splitlines():
        if line.endswith(" FOUND"):
            p, _, virus = line[:-len(" FOUND")].rpartition(": ")
            hits[p] = virus
    return hits


def main():
    parser = argparse.ArgumentParser(description="Scan audio files for embedded malware payloads.")
    parser.add_argument("folder", type=Path, help="folder of audio files to scan (recursively)")
    args = parser.parse_args()

    if not args.folder.is_dir():
        raise SystemExit(f"Error: folder not found: {args.folder}")

    files = sorted(f for f in args.folder.rglob("*") if f.is_file() and f.suffix.lower() in AUDIO_EXTS)
    if not files:
        raise SystemExit(f"Error: no audio files found in {args.folder}")

    print(f"Scanning {len(files)} audio file(s) for embedded payloads...")
    flagged = {}
    for f in files:
        findings = scan_file(f)
        if findings:
            flagged[f] = findings
            print(f"SUSPICIOUS {f}: {'; '.join(findings)}")

    clam = run_clamav(args.folder)
    if clam is None:
        print("Note: clamscan not found, skipped antivirus scan (`brew install clamav && freshclam` to enable).")
    else:
        print("ClamAV scan done.")
        for p, virus in clam.items():
            flagged.setdefault(Path(p), []).append(f"ClamAV: {virus}")
            print(f"INFECTED {p}: {virus}")

    if flagged:
        raise SystemExit(f"{len(flagged)} suspicious file(s) found. Don't open them; delete or inspect them.")
    print(f"All {len(files)} file(s) look clean.")


if __name__ == "__main__":
    main()
