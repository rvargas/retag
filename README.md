# retag

Rename MP3 files based on their ID3 tags using a custom format string.

## Installation

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

## Usage

```bash
uv run retag "<format>" <file_or_dir> [<file_or_dir> ...] [--dry-run]
```

### Placeholders

| Token | Tag         |
|-------|-------------|
| `%s`  | Song title  |
| `%a`  | Album       |
| `%r`  | Artist      |
| `%n`  | Track number (auto zero-padded based on batch size) |
| `%y`  | Year        |
| `%g`  | Genre       |
| `%d`  | Disc number |

### Examples

```bash
# Preview without renaming
uv run retag --dry-run "%n - %s" music/

# 01 - Song Title.mp3
uv run retag "%n - %s" music/

# Artist - Song Title [2024].mp3
uv run retag "%r - %s [%y]" music/

# Artist - Album - Song Title.mp3
uv run retag "%r - %a - %s" *.mp3
```

### Notes

- `--dry-run` / `-n` previews renames without touching files.
- Track numbers are zero-padded to the width of the highest track in the batch (e.g. 15 tracks → `01`–`15`, 100 tracks → `001`–`100`).
- Files are skipped if the target name already exists (no overwrites).
- Characters illegal in filenames are replaced with `_`.
