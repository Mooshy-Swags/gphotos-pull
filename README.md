# gphotos-pull

Download every image from a link-shared Google Photos album into a wallpaper
directory, skipping files whose contents already exist there.

Unofficial: it parses the public shared-album page, so it may break if Google
changes the page format.

## Installation

Requires Python 3 (standard library only; no dependencies).

```sh
git clone https://github.com/Mooshy-Swags/gphotos-pull.git
cd gphotos-pull
install -Dm755 gphotos_pull.py ~/.local/bin/gphotos-pull
```

Make sure `~/.local/bin` is on your `PATH` (it usually already is on desktop
Linux). That's it — `gphotos-pull` is now available as a command.

To update later:

```sh
cd gphotos-pull && git pull
install -Dm755 gphotos_pull.py ~/.local/bin/gphotos-pull
```

## Usage

```sh
gphotos-pull <album-url> [--dest DIR] [--dry-run]
```

- `<album-url>` — a shared album link (`photos.app.goo.gl/...` or
  `photos.google.com/share/...`). The album must be shared by link.
- `--dest DIR` — destination directory (default: `~/Pictures/Wallpapers`).
- `--dry-run` — list the items in the album without writing anything.

Example:

```sh
gphotos-pull https://photos.app.goo.gl/QyRvwGamVG7p1Byf7 --dest ~/Pictures/Wallpapers
```

Files are saved as `gphotos_<hash>.<ext>`. Items already present in the
destination are skipped before downloading; new items are also deduplicated
against existing files by content hash. Videos and unsupported formats are
skipped.
