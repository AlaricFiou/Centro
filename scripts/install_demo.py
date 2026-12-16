"""Download the demo library and write the license of each media

Usage: uv run python scripts/install_demo.py [folder]
The default folder is demo-media. Files already downloaded are skipped.
"""

from __future__ import annotations

import json
import shutil
import sys
import urllib.request
from collections.abc import Callable
from pathlib import Path

MANIFEST = Path(__file__).resolve().parent.parent / "demo" / "manifest.json"
REQUIRED = ("file", "title", "author", "license", "license_url", "source")
# Blender publishes its open movies on its own PeerTube server
PEERTUBE = "https://video.blender.org"
MAX_HEIGHT = 720  # enough for the demo and much faster to download than 4K


def load_manifest(path: Path = MANIFEST) -> list[dict[str, str]]:
    entries = json.loads(path.read_text(encoding="utf-8"))
    for entry in entries:
        missing = [key for key in REQUIRED if not entry.get(key)]
        if not entry.get("url") and not entry.get("peertube"):
            missing.append("url or peertube")
        if missing:
            raise ValueError(f"{entry.get('file', '?')} is missing {', '.join(missing)}")
    return entries


def _fetch_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=60) as response:
        return json.load(response)


def resolve_url(entry: dict[str, str], fetch_json: Callable[[str], dict] = _fetch_json) -> str:
    """Return the direct download link of an entry"""
    if entry.get("url"):
        return entry["url"]
    video = fetch_json(f"{PEERTUBE}/api/v1/videos/{entry['peertube']}")
    files = list(video.get("files", []))
    for playlist in video.get("streamingPlaylists", []):
        files += playlist.get("files", [])
    files = [f for f in files if f.get("resolution", {}).get("id", 0) > 0]
    if not files:
        raise ValueError(f"no video file for {entry['peertube']}")
    # Best quality up to MAX_HEIGHT, or the smallest one if all are bigger
    small = [f for f in files if f["resolution"]["id"] <= MAX_HEIGHT]
    best = max(small, key=_height) if small else min(files, key=_height)
    return best["fileDownloadUrl"]


def _height(file: dict) -> int:
    return file["resolution"]["id"]


def download(url: str, target: Path) -> bool:
    """Return False when the file was already there"""
    if target.exists():
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    # Download to a .part file so a cut download is never taken for a real media
    with urllib.request.urlopen(url, timeout=60) as response, partial.open("wb") as out:
        shutil.copyfileobj(response, out)
    partial.rename(target)
    return True


def write_licenses(entries: list[dict[str, str]], folder: Path) -> None:
    lines = [
        "# Demo library licenses",
        "",
        "| File | Title | Author | License | Source |",
        "| --- | --- | --- | --- | --- |",
    ]
    for e in entries:
        license_link = f"[{e['license']}]({e['license_url']})"
        lines.append(
            f"| `{e['file']}` | {e['title']} | {e['author']} | {license_link} | {e['source']} |"
        )
    (folder / "LICENSES.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def install(folder: Path, entries: list[dict[str, str]]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for number, entry in enumerate(entries, start=1):
        target = folder / entry["file"]
        print(f"[{number}/{len(entries)}] {entry['file']}", end=" ", flush=True)
        try:
            if target.exists():
                print("already there")
                continue
            download(resolve_url(entry), target)
            print("downloaded")
        except (OSError, ValueError) as error:
            print(f"FAILED ({error})")
    write_licenses(entries, folder)
    print(f"Done: {folder.resolve()}")


def main() -> int:
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("demo-media")
    install(folder, load_manifest())
    return 0


if __name__ == "__main__":
    sys.exit(main())
