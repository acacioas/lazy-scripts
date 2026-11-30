#!/usr/bin/env python3
"""Self-check: name building from tags, and a real dry-run/apply on generated tagged files."""

import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).parent / "rename-by-tags.py"
spec = importlib.util.spec_from_file_location("rename", SCRIPT)
rename = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rename)


def test_new_name():
    assert rename.new_name({"track": "6/12", "title": "Karma Police"}, ".MP3") == "06 - Karma Police.mp3"
    assert rename.new_name({"tracknumber": "3", "title": "AC/DC: Live?"}, ".flac") == "03 - AC_DC_ Live_.flac"
    assert rename.new_name({"title": "No Track"}, ".mp3") is None
    assert rename.new_name({"track": "1"}, ".mp3") is None
    assert rename.new_name({"track": "6", "title": "T", "disc": "2/2"}, ".mp3", multi_disc=True) == "2-06 - T.mp3"
    assert rename.new_name({"track": "6", "title": "T"}, ".mp3", multi_disc=True) is None  # no disc tag
    assert rename.is_multi_disc({"disc": "1/2"}) and rename.is_multi_disc({"discnumber": "2"})
    assert rename.is_multi_disc({"discnumber": "1", "disctotal": "2"})
    assert not rename.is_multi_disc({"disc": "1/1"}) and not rename.is_multi_disc({})


def test_end_to_end(tmp: Path):
    for fname, ext, track, title in [("a", ".mp3", "2/10", "Second"), ("b", ".ogg", "1", "First"), ("c", ".mp3", "", "")]:
        meta = ["-metadata", f"track={track}", "-metadata", f"title={title}"] if title else []
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                        "-i", "sine=duration=1", *meta, str(tmp / f"{fname}{ext}")], check=True)

    run = lambda *a: subprocess.run([sys.executable, str(SCRIPT), str(tmp), *a], check=True)
    run()
    assert sorted(p.name for p in tmp.iterdir()) == ["a.mp3", "b.ogg", "c.mp3"]  # dry run touches nothing
    run("--apply")
    assert sorted(p.name for p in tmp.iterdir()) == ["01 - First.ogg", "02 - Second.mp3", "c.mp3"]


def test_double_album(tmp: Path):
    # Same track number + title on both discs: would collide without the disc prefix.
    for fname, disc in [("x", "1/2"), ("y", "2/2")]:
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                        "-i", "sine=duration=1", "-metadata", "track=1", "-metadata", "title=Intro",
                        "-metadata", f"disc={disc}", str(tmp / f"{fname}.mp3")], check=True)
    subprocess.run([sys.executable, str(SCRIPT), str(tmp), "--apply"], check=True)
    assert sorted(p.name for p in tmp.iterdir()) == ["1-01 - Intro.mp3", "2-01 - Intro.mp3"]


if __name__ == "__main__":
    test_new_name()
    with tempfile.TemporaryDirectory() as tmp:
        test_end_to_end(Path(tmp))
    with tempfile.TemporaryDirectory() as tmp:
        test_double_album(Path(tmp))
    print("OK")
