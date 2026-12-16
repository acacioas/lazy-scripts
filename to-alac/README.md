# to-alac

Got a folder of FLAC (or WAV, AIFF, APE, WavPack...) that Apple Music won't play? This script converts every file of the format you name to Apple Lossless (ALAC, `.m4a`), keeping tags and cover art.

## What it does

1. **Picks** every file in the input folder with the extension you give (case doesn't matter).
2. **Converts** it to ALAC with ffmpeg. Lossless to lossless, so the audio is bit-identical, and 24-bit stays 24-bit.
3. **Keeps** all tags and embedded cover art, and saves `name.m4a` to the output folder.

## Requirements

- Python 3
- [ffmpeg](https://ffmpeg.org/) on your `PATH`

```
brew install ffmpeg
```

> Tested on macOS only.

## Usage

```
python to-alac.py FORMAT INPUT_DIR OUTPUT_DIR
```

`FORMAT` is one of `flac`, `wav`, `aiff`, `aif`, `ape`, `wv`, `tta`. Lossy formats (mp3, ogg...) are refused: putting them in ALAC only makes the files bigger, it can't bring the lost quality back.

Only files directly inside `INPUT_DIR` are converted (no subfolders). Existing files in `OUTPUT_DIR` with the same name are overwritten.

## Example

```
python to-alac.py flac ./album ./album-alac
```

```
[1/2] 01 - Airbag.flac -> 01 - Airbag.m4a
[2/2] 02 - Paranoid Android.flac -> 02 - Paranoid Android.m4a
Done: 2/2 file(s) written to './album-alac'.
```

## Notes

- A file that fails doesn't stop the batch. It's reported at the end, and the script exits non-zero if anything failed.
- Run `python test_to_alac.py` to check it works on your machine.
