# check-audio-integrity

Downloaded a pile of songs from who-knows-where and want to know if anything nasty is hiding in them? This script scans a folder (recursively) of audio files for embedded malware payloads and, if ClamAV is installed, runs a real antivirus scan too.

## What it does

1. **Finds** every audio file under the folder, subfolders included (mp3, m4a, mp4, aac, flac, wav, ogg, opus, wma, aiff).
2. **Searches each file's bytes** (audio data and tags) for things that have no business being in a song:
   - Windows executables (verified `MZ` → `PE` header, or the DOS stub string)
   - Linux (ELF) and macOS (Mach-O, universal) executables
   - ZIP, RAR and 7-Zip archives
   - Script code: `<script`, `javascript:`, `powershell`, `cmd.exe`, `WScript.Shell`, `/bin/sh`
3. **Runs ClamAV** (`clamscan -r`) over the folder if it's installed. If not, it says so and skips that step.
4. **Reports** each suspicious file and what it found at which byte offset, and exits non-zero if anything was flagged.

## Requirements

- Python 3
- Optional: [ClamAV](https://www.clamav.net/) for a real antivirus scan

```
brew install clamav && freshclam
```

> Tested on macOS only.

## Usage

```
python check-audio-integrity.py FOLDER
```

## Example

```
python check-audio-integrity.py ~/Downloads/music
```

```
Scanning 116 audio file(s) for embedded payloads...
SUSPICIOUS /Users/me/Downloads/music/song.mp3: macOS universal executable @ 0x0
ClamAV scan done.
1 suspicious file(s) found. Don't open them; delete or inspect them.
```

## Notes

- This is a heuristic. A clean report means nothing obviously suspicious was found, not that the files are proven safe. ClamAV makes it a lot stronger.
- Signatures check header fields as well as the magic bytes, because bare 4-byte magics show up by chance in compressed audio. On a 116-song library that produced zero false positives.
- A real audio file can't run code by being played. The risk is a renamed executable, or a file built to exploit a bug in a specific player. Keep your player up to date.
