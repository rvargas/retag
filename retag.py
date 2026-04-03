#!/usr/bin/env python3
"""
MP3 renamer — renames files based on their ID3 tags.

Placeholders:
  %s  song title
  %a  album
  %r  artist
  %n  track number
  %y  year
  %g  genre
  %d  disc number

Example:
  python rename.py "%n - %s" music/
  python rename.py "%r - %s [%y]" *.mp3
"""

import argparse
import re
import sys
from pathlib import Path

try:
    from mutagen.id3 import ID3, ID3NoHeaderError
except ImportError:
    sys.exit("mutagen is required: pip install mutagen")

PLACEHOLDERS = {
    "%s": ("TIT2", "Unknown Title"),
    "%a": ("TALB", "Unknown Album"),
    "%r": ("TPE1", "Unknown Artist"),
    "%n": ("TRCK", "00"),
    "%y": ("TDRC", "0000"),
    "%g": ("TCON", "Unknown Genre"),
    "%d": ("TPOS", "1"),
}

INVALID_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def get_tag(tags, frame_id, fallback):
    frame = tags.get(frame_id)
    if frame is None:
        return fallback
    value = str(frame).strip()
    # Track/disc numbers often come as "1/12" — keep only the number
    if "/" in value:
        value = value.split("/")[0]
    return value if value else fallback


def read_track_number(tags):
    """Return the track number as an int, or None if not present/numeric."""
    value = get_tag(tags, "TRCK", "")
    return int(value) if value.isdigit() else None


def max_track_in_batch(paths):
    """Scan all files and return the highest track number found."""
    maximum = 0
    for path in paths:
        try:
            tags = ID3(path)
            n = read_track_number(tags)
            if n is not None and n > maximum:
                maximum = n
        except Exception:
            pass
    return maximum


def build_name(fmt, tags, track_pad):
    name = fmt
    for placeholder, (frame_id, fallback) in PLACEHOLDERS.items():
        value = get_tag(tags, frame_id, fallback)
        if frame_id == "TRCK" and value.isdigit():
            value = value.zfill(track_pad)
        name = name.replace(placeholder, value)
    # Sanitize characters that are illegal in filenames
    name = INVALID_CHARS.sub("_", name)
    return name


def rename_file(path: Path, fmt: str, dry_run: bool, track_pad: int) -> bool:
    try:
        tags = ID3(path)
    except ID3NoHeaderError:
        print(f"  SKIP  {path.name}  (no ID3 header)")
        return False
    except Exception as e:
        print(f"  ERROR {path.name}  ({e})")
        return False

    new_stem = build_name(fmt, tags, track_pad)
    new_name = new_stem + ".mp3"
    new_path = path.parent / new_name

    if new_path == path:
        print(f"  SAME  {path.name}")
        return True

    if new_path.exists():
        print(f"  CLASH {path.name} -> {new_name}  (target exists, skipped)")
        return False

    if dry_run:
        print(f"  DRY   {path.name} -> {new_name}")
    else:
        path.rename(new_path)
        print(f"  OK    {path.name} -> {new_name}")

    return True


def collect_mp3s(targets):
    paths = []
    for target in targets:
        p = Path(target)
        if p.is_dir():
            paths.extend(sorted(p.glob("*.mp3")))
        elif p.suffix.lower() == ".mp3" and p.is_file():
            paths.append(p)
        else:
            print(f"  WARN  {target} is not an mp3 file or directory, skipped")
    return paths


def main():
    parser = argparse.ArgumentParser(
        description="Rename MP3 files using their ID3 tags.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "format",
        help='Naming format, e.g. "%%n - %%s" or "%%r - %%a - %%s"',
    )
    parser.add_argument(
        "targets",
        nargs="+",
        metavar="FILE_OR_DIR",
        help="MP3 files or directories to process",
    )
    parser.add_argument(
        "--dry-run", "-n",
        action="store_true",
        help="Preview renames without making changes",
    )
    args = parser.parse_args()

    paths = collect_mp3s(args.targets)
    if not paths:
        sys.exit("No MP3 files found.")

    # Determine zero-padding width from the highest track number in the batch
    track_pad = 1
    if "%n" in args.format:
        highest = max_track_in_batch(paths)
        track_pad = len(str(highest)) if highest > 0 else 1

    print(f"Format: {args.format}")
    if args.dry_run:
        print("Dry run — no files will be renamed.\n")

    ok = sum(rename_file(p, args.format, args.dry_run, track_pad) for p in paths)
    print(f"\n{ok}/{len(paths)} files processed.")


if __name__ == "__main__":
    main()
