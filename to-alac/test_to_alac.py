#!/usr/bin/env python3
"""Self-check: convert generated 16/24-bit flac (with tags + cover) and wav to ALAC, verify lossless round trip."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).parent / "to-alac.py"
FF = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]


def probe(path: Path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def pcm_md5(path: Path):
    return subprocess.run([*FF, "-i", str(path), "-map", "0:a", "-c:a", "pcm_s32le", "-f", "md5", "-"],
                          capture_output=True, text=True, check=True).stdout.strip()


def main(tmp: Path):
    src, out = tmp / "src", tmp / "out"
    src.mkdir()
    cover = tmp / "cover.png"
    subprocess.run([*FF, "-f", "lavfi", "-i", "color=red:s=64x64", "-frames:v", "1", str(cover)], check=True)
    subprocess.run([*FF, "-f", "lavfi", "-i", "sine=duration=1", "-i", str(cover), "-map", "0", "-map", "1",
                    "-c:v", "copy", "-disposition:v", "attached_pic", "-metadata", "title=Hi",
                    "-sample_fmt", "s16", str(src / "a.flac")], check=True)
    subprocess.run([*FF, "-f", "lavfi", "-i", "sine=duration=1", "-sample_fmt", "s32",
                    "-bits_per_raw_sample", "24", str(src / "b.FLAC")], check=True)
    subprocess.run([*FF, "-f", "lavfi", "-i", "sine=duration=1", str(src / "c.wav")], check=True)

    subprocess.run([sys.executable, str(SCRIPT), "flac", str(src), str(out)], check=True)
    assert sorted(p.name for p in out.iterdir()) == ["a.m4a", "b.m4a"]  # wav ignored

    a = probe(out / "a.m4a")
    assert a["streams"][0]["codec_name"] == "alac"
    assert any(s["codec_type"] == "video" for s in a["streams"]), "cover art lost"
    assert a["format"]["tags"]["title"] == "Hi"
    assert probe(out / "b.m4a")["streams"][0]["bits_per_raw_sample"] == "24"
    for name in ["a", "b"]:
        assert pcm_md5(out / f"{name}.m4a") == pcm_md5(next(src.glob(f"{name}.*"))), f"{name} not lossless"


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        main(Path(tmp))
    print("OK")
