# rename-by-tags

Got a folder of songs named `track_01_final.mp3`, `AUD-2024...m4a` and so on? This script renames each one to `NN - Title.ext` using its own track number and title tags.

## What it does

1. **Reads** each file's tags with ffprobe (ID3 for mp3, Vorbis comments for flac/ogg/opus, MP4 atoms for m4a).
2. **Builds** a new name: `06 - Karma Police.mp3`. The track number is zero-padded (`6/12` becomes `06`). For a multi-disc album, every file gets the disc number in front: `1-06 - Karma Police.mp3`, `2-01 - ...`. Characters that aren't allowed in filenames (`/ \ : * ? " < > |`) become `_`.
3. **Previews** the renames by default. Nothing changes until you pass `--apply`.
4. **Skips** files with no track number or title tag, and files whose new name is already taken (so nothing gets overwritten).

## Requirements

- Python 3
- [ffmpeg](https://ffmpeg.org/) (for `ffprobe`) on your `PATH`

```
brew install ffmpeg
```

> Tested on macOS only.

## Usage

```
python rename-by-tags.py FOLDER            # dry run: shows what would change
python rename-by-tags.py FOLDER --apply    # actually renames
```

Only files directly inside `FOLDER` are renamed (no subfolders).

## Example

```
python rename-by-tags.py ./ok-computer --apply
```

```
track_06.mp3 -> 06 - Karma Police.mp3
track_07.mp3 -> 07 - Fitter Happier.mp3
SKIP untitled.mp3: missing track number or title tag
Renamed 2 file(s), skipped 1.
```

## Notes

- A folder counts as multi-disc when any file's disc tag is above 1, or says there's more than one disc (`1/2`). Then every file gets a disc prefix. A file in that folder with no disc tag is skipped rather than guessed.
