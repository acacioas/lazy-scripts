#!/usr/bin/env python3
"""
rename-by-tags.py

Rename every audio file in a folder to "NN - Title.ext" using its own
track number and title tags (ID3 / Vorbis / MP4 metadata, read via ffprobe).
Multi-disc albums (any disc tag > 1, e.g. "1/2") get "D-NN - Title.ext".

Dry run by default: prints the planned renames. Pass --apply to rename.
Files missing a track number or title are skipped.

Usage:
    python rename-by-tags.py FOLDER           # preview
    python rename-by-tags.py FOLDER --apply   # rename
"""

import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path

AUDIO_EXTS = {".mp3", ".m4a", ".mp4", ".aac", ".flac", ".wav", ".ogg", ".opus", ".wma", ".aiff", ".aif"}
ILLEGAL_CHARS = re.compile(r'[/\\:*?"<>|\x00-\x1f]')


def read_tags(path: Path) -> dict:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format_tags:stream_tags", "-of", "json", str(path)],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        return {}
    info = json.loads(result.stdout)
    tags = {}
    # ogg/opus keep tags on the stream, everything else on the format.
    for stream in info.get("streams", []):
        tags.update(stream.get("tags", {}))
    tags.update(info.get("format", {}).get("tags", {}))
    return {k.lower(): v for k, v in tags.items()}


def disc_numbers(tags: dict):
    """'2/3' -> [2, 3]; ID3/MP4 use 'disc', Vorbis uses 'discnumber'/'disctotal'."""
    raw = f"{tags.get('disc', '') or tags.get('discnumber', '')}/{tags.get('disctotal', '')}"
    return [int(n) for n in re.findall(r"\d+", raw)]


def is_multi_disc(tags: dict) -> bool:
    return any(n > 1 for n in disc_numbers(tags))


def new_name(tags: dict, ext: str, multi_disc: bool = False):
    """'06 - Title.mp3' ('1-06 - Title.mp3' for multi-disc), or None if a needed tag is missing."""
    track = re.match(r"\s*(\d+)", tags.get("track", "") or tags.get("tracknumber", ""))
    title = ILLEGAL_CHARS.sub("_", tags.get("title", "")).strip(" .")
    if not track or not title:
        return None
    prefix = f"{int(track.group(1)):02d}"
    if multi_disc:
        discs = disc_numbers(tags)
        if not discs:
            return None
        prefix = f"{discs[0]}-{prefix}"
    return f"{prefix} - {title}{ext.lower()}"


def main():
    parser = argparse.ArgumentParser(description='Rename audio files to "NN - Title.ext" from their tags.')
    parser.add_argument("folder", type=Path, help="folder of audio files to rename")
    parser.add_argument("--apply", action="store_true", help="actually rename (default: dry run)")
    args = parser.parse_args()

    if shutil.which("ffprobe") is None:
        raise SystemExit("Error: ffprobe not found on PATH. Install it (e.g. `brew install ffmpeg`).")
    if not args.folder.is_dir():
        raise SystemExit(f"Error: folder not found: {args.folder}")

    files = sorted(f for f in args.folder.iterdir() if f.is_file() and f.suffix.lower() in AUDIO_EXTS)
    if not files:
        raise SystemExit(f"Error: no audio files found in {args.folder}")

    all_tags = {f: read_tags(f) for f in files}
    # One disc-2 file means the whole folder is a multi-disc album: prefix every file.
    multi_disc = any(is_multi_disc(t) for t in all_tags.values())
    if multi_disc:
        print('Multi-disc album detected: naming files "D-NN - Title".')

    planned = set()
    renamed = skipped = 0
    for f in files:
        name = new_name(all_tags[f], f.suffix, multi_disc)
        if name is None:
            print(f"SKIP {f.name}: missing {'track number, title, or disc number' if multi_disc else 'track number or title'} tag")
            skipped += 1
            continue
        if name == f.name:
            continue
        target = f.with_name(name)
        # samefile() allows case-only renames on macOS's case-insensitive disk.
        if name.lower() in planned or (target.exists() and not target.samefile(f)):
            print(f"SKIP {f.name}: '{name}' already taken")
            skipped += 1
            continue
        planned.add(name.lower())
        print(f"{f.name} -> {name}")
        if args.apply:
            f.rename(target)
        renamed += 1

    verb = "Renamed" if args.apply else "Would rename"
    print(f"{verb} {renamed} file(s), skipped {skipped}.")
    if not args.apply and renamed:
        print("Dry run. Re-run with --apply to rename.")


if __name__ == "__main__":
    main()
