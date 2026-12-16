"""Download the demo library and write the license of each media

Usage: uv run python scripts/install_demo.py [folder]
The default folder is demo-media. Files already downloaded are skipped.

An entry of demo/manifest.json gives one of:
- url: a direct link to the file
- peertube: the id of a video on video.blender.org
- archive: the id of an album on archive.org, all its tracks and its cover go in the folder "file"
"""

from __future__ import annotations

import json
import shutil
import sys
import urllib.parse
import urllib.request
from collections.abc import Callable
from pathlib import Path, PurePath

MANIFEST = Path(__file__).resolve().parent.parent / "demo" / "manifest.json"
REQUIRED = ("file", "title", "author", "license", "license_url", "source")
SOURCES = ("url", "peertube", "archive")
# Blender publishes its open movies on its own PeerTube server
PEERTUBE = "https://video.blender.org"
ARCHIVE = "https://archive.org"
MAX_HEIGHT = 720  # enough for the demo and much faster to download than 4K
AUDIO_PREFERENCE = (".mp3", ".ogg", ".flac")
IMAGE_SUFFIXES = (".jpg", ".jpeg", ".png")
# Some sites refuse requests without a user agent
HEADERS = {"User-Agent": "Centro-demo-installer/1.0 (school project)"}

FetchJson = Callable[[str], dict]


def load_manifest(path: Path = MANIFEST) -> list[dict[str, str]]:
    entries = json.loads(path.read_text(encoding="utf-8"))
    for entry in entries:
        missing = [key for key in REQUIRED if not entry.get(key)]
        if not any(entry.get(key) for key in SOURCES):
            missing.append("url or peertube or archive")
        if missing:
            raise ValueError(f"{entry.get('file', '?')} is missing {', '.join(missing)}")
    return entries


def _open(url: str):
    return urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=60)


def _fetch_json(url: str) -> dict:
    with _open(url) as response:
        return json.load(response)


def files_to_download(
    entry: dict[str, str], fetch_json: FetchJson = _fetch_json
) -> list[tuple[str, str]]:
    """Return the (download link, file inside the demo folder) pairs of an entry"""
    if entry.get("url"):
        return [(entry["url"], entry["file"])]
    if entry.get("peertube"):
        return [(_peertube_url(entry["peertube"], fetch_json), entry["file"])]
    return _archive_tracks(entry["archive"], entry["file"], fetch_json)


def _peertube_url(video_id: str, fetch_json: FetchJson) -> str:
    video = fetch_json(f"{PEERTUBE}/api/v1/videos/{video_id}")
    files = list(video.get("files", []))
    for playlist in video.get("streamingPlaylists", []):
        files += playlist.get("files", [])
    files = [f for f in files if f.get("resolution", {}).get("id", 0) > 0]
    if not files:
        raise ValueError(f"no video file for {video_id}")
    # Best quality up to MAX_HEIGHT, or the smallest one if all are bigger
    small = [f for f in files if f["resolution"]["id"] <= MAX_HEIGHT]
    best = max(small, key=_height) if small else min(files, key=_height)
    return best["fileDownloadUrl"]


def _height(file: dict) -> int:
    return file["resolution"]["id"]


def _archive_tracks(item: str, folder: str, fetch_json: FetchJson) -> list[tuple[str, str]]:
    metadata = fetch_json(f"{ARCHIVE}/metadata/{item}")
    audio = [
        f["name"]
        for f in metadata.get("files", [])
        if PurePath(f["name"]).suffix.lower() in AUDIO_PREFERENCE
    ]
    # Keep the files uploaded by the artist, not the copies made by archive.org
    originals = [
        f["name"]
        for f in metadata.get("files", [])
        if f["name"] in audio and f.get("source") == "original"
    ]
    # One file per track: the same track can exist in several formats
    by_track: dict[str, str] = {}
    for name in sorted(originals or audio, key=_format_rank):
        by_track.setdefault(PurePath(name).stem, name)
    if not by_track:
        raise ValueError(f"no audio file in {item}")
    files = [
        (f"{ARCHIVE}/download/{item}/{urllib.parse.quote(name)}", f"{folder}/{name}")
        for name in sorted(by_track.values())
    ]
    cover = _cover_of(metadata)
    if cover:
        # Saved as cover.jpg so the media center shows it as the album cover
        suffix = PurePath(cover).suffix.lower()
        files.append(
            (f"{ARCHIVE}/download/{item}/{urllib.parse.quote(cover)}", f"{folder}/cover{suffix}")
        )
    return files


def _cover_of(metadata: dict) -> str | None:
    images = sorted(
        f["name"]
        for f in metadata.get("files", [])
        if PurePath(f["name"]).suffix.lower() in IMAGE_SUFFIXES and f.get("source") == "original"
    )
    for name in images:
        if any(word in name.lower() for word in ("cover", "front", "folder")):
            return name
    return images[0] if images else None


def _format_rank(name: str) -> int:
    return AUDIO_PREFERENCE.index(PurePath(name).suffix.lower())


def download(url: str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    # Download to a .part file so a cut download is never taken for a real media
    with _open(url) as response, partial.open("wb") as out:
        shutil.copyfileobj(response, out)
    partial.rename(target)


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


def install(
    folder: Path, entries: list[dict[str, str]], fetch_json: FetchJson = _fetch_json
) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for number, entry in enumerate(entries, start=1):
        print(f"[{number}/{len(entries)}] {entry['file']}")
        try:
            files = files_to_download(entry, fetch_json)
        except (OSError, ValueError) as error:
            print(f"    FAILED ({error})")
            continue
        for url, name in files:
            target = folder / name
            if target.exists():
                print(f"    {name}: already there")
                continue
            try:
                download(url, target)
                print(f"    {name}: downloaded")
            except (OSError, ValueError) as error:
                print(f"    {name}: FAILED ({error})")
    write_licenses(entries, folder)
    print(f"Done: {folder.resolve()}")


def main() -> int:
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("demo-media")
    install(folder, load_manifest())
    return 0


if __name__ == "__main__":
    sys.exit(main())
