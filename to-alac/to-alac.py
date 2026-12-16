#!/usr/bin/env python3
"""
to-alac.py

Convert every file of a given lossless format in a folder (flac, wav, aiff,
ape, wv, ...) to Apple Lossless (ALAC, .m4a), keeping tags and cover art.
Lossless to lossless, so the audio is bit-identical.

Usage:
    python to-alac.py flac INPUT_DIR OUTPUT_DIR
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

# Lossy formats are refused: wrapping them in ALAC only makes them bigger.
LOSSLESS = ["flac", "wav", "aiff", "aif", "ape", "wv", "tta"]


def convert(input_file: Path, output_file: Path):
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
           "-i", str(input_file), "-map", "0:a", "-map", "0:v?",
           "-map_metadata", "0", "-c:a", "alac",
           "-c:v", "copy", "-disposition:v", "attached_pic",
           str(output_file)]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())


def main():
    parser = argparse.ArgumentParser(description="Convert a folder of lossless audio to Apple Lossless (.m4a).")
    parser.add_argument("format", choices=LOSSLESS, help="source format (file extension) to convert")
    parser.add_argument("input_dir", type=Path, help="folder with the source files")
    parser.add_argument("output_dir", type=Path, help="folder to write .m4a files to")
    args = parser.parse_args()

    if shutil.which("ffmpeg") is None:
        raise SystemExit("Error: ffmpeg not found on PATH. Install it (e.g. `brew install ffmpeg`).")
    if not args.input_dir.is_dir():
        raise SystemExit(f"Error: input folder not found: {args.input_dir}")

    files = sorted(f for f in args.input_dir.iterdir()
                   if f.is_file() and f.suffix.lower() == f".{args.format}")
    if not files:
        raise SystemExit(f"Error: no .{args.format} files found in {args.input_dir}")

    args.output_dir.mkdir(parents=True, exist_ok=True)

    failures = []
    for i, f in enumerate(files, start=1):
        progress = f"[{i}/{len(files)}]"
        try:
            convert(f, args.output_dir / f"{f.stem}.m4a")
            print(f"{progress} {f.name} -> {f.stem}.m4a")
        except RuntimeError as e:
            print(f"{progress} {f.name}: FAILED: {e}", file=sys.stderr)
            failures.append(f.name)

    print(f"Done: {len(files) - len(failures)}/{len(files)} file(s) written to '{args.output_dir}'.")
    if failures:
        raise SystemExit(f"{len(failures)} file(s) failed: {', '.join(failures)}")


if __name__ == "__main__":
    main()
