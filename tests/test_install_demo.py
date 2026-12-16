import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "install_demo.py"
_spec = importlib.util.spec_from_file_location("install_demo", SCRIPT)
install_demo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(install_demo)

LICENSE = {
    "title": "Sintel (2010)",
    "author": "Blender Foundation",
    "license": "CC BY 3.0",
    "license_url": "https://creativecommons.org/licenses/by/3.0/",
    "source": "https://durian.blender.org",
}


def entry(**fields: str) -> dict[str, str]:
    return {**LICENSE, **fields}


def test_the_real_manifest_is_complete_and_has_no_duplicates() -> None:
    entries = install_demo.load_manifest()
    files = [e["file"] for e in entries]
    assert len(files) == len(set(files))


def test_an_entry_without_license_is_refused(tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.json"
    manifest.write_text('[{"url": "x", "file": "a.mkv", "title": "A"}]', encoding="utf-8")
    with pytest.raises(ValueError, match="license"):
        install_demo.load_manifest(manifest)


def test_an_entry_needs_somewhere_to_download_from(tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.json"
    fields = '"file": "a.mkv", "title": "A", "author": "B", "license": "CC BY 3.0"'
    manifest.write_text(f'[{{{fields}, "license_url": "u", "source": "s"}}]', encoding="utf-8")
    with pytest.raises(ValueError, match="url or peertube or archive"):
        install_demo.load_manifest(manifest)


def test_install_downloads_skips_existing_and_writes_licenses(tmp_path: Path) -> None:
    source = tmp_path / "source.mkv"
    source.write_bytes(b"video")
    folder = tmp_path / "demo"
    entries = [entry(url=source.as_uri(), file="Show/Season 1/S01E01.mkv")]

    install_demo.install(folder, entries)
    assert (folder / "Show" / "Season 1" / "S01E01.mkv").read_bytes() == b"video"
    assert "CC BY 3.0" in (folder / "LICENSES.md").read_text()

    source.write_bytes(b"changed")
    install_demo.install(folder, entries)
    assert (folder / "Show" / "Season 1" / "S01E01.mkv").read_bytes() == b"video"


def test_a_failed_download_does_not_stop_the_others(tmp_path: Path) -> None:
    good = tmp_path / "good.mkv"
    good.write_bytes(b"ok")
    folder = tmp_path / "demo"
    entries = [
        entry(url=(tmp_path / "missing.mkv").as_uri(), file="a.mkv"),
        entry(url=good.as_uri(), file="b.mkv"),
    ]
    install_demo.install(folder, entries)
    assert not (folder / "a.mkv").exists()
    assert (folder / "b.mkv").read_bytes() == b"ok"


def test_peertube_entry_picks_the_best_file_up_to_720p() -> None:
    video = {
        "files": [],
        "streamingPlaylists": [
            {
                "files": [
                    {"resolution": {"id": 0}, "fileDownloadUrl": "audio-only"},
                    {"resolution": {"id": 1080}, "fileDownloadUrl": "1080.mp4"},
                    {"resolution": {"id": 720}, "fileDownloadUrl": "720.mp4"},
                    {"resolution": {"id": 480}, "fileDownloadUrl": "480.mp4"},
                ]
            }
        ],
    }
    asked: list[str] = []

    def fetch(url: str) -> dict:
        asked.append(url)
        return video

    files = install_demo.files_to_download({"peertube": "abc", "file": "a.mp4"}, fetch)
    assert files == [("720.mp4", "a.mp4")]
    assert asked == ["https://video.blender.org/api/v1/videos/abc"]


def test_peertube_entry_falls_back_to_the_smallest_file() -> None:
    video = {"files": [{"resolution": {"id": 2160}, "fileDownloadUrl": "4k.mp4"}]}
    files = install_demo.files_to_download({"peertube": "abc", "file": "a.mp4"}, lambda _: video)
    assert files == [("4k.mp4", "a.mp4")]


def test_archive_entry_lists_each_track_once_in_the_preferred_format() -> None:
    metadata = {
        "files": [
            {"name": "01 Intro.mp3", "source": "original"},
            {"name": "01 Intro.ogg", "source": "derivative"},
            {"name": "02 Night Walk.ogg", "source": "original"},
            {"name": "02 Night Walk.mp3", "source": "original"},
            {"name": "cover.jpg", "source": "original"},
        ]
    }
    files = install_demo.files_to_download(
        {"archive": "album-1", "file": "Music/Artist/Album"}, lambda _: metadata
    )
    assert files == [
        ("https://archive.org/download/album-1/01%20Intro.mp3", "Music/Artist/Album/01 Intro.mp3"),
        (
            "https://archive.org/download/album-1/02%20Night%20Walk.mp3",
            "Music/Artist/Album/02 Night Walk.mp3",
        ),
        ("https://archive.org/download/album-1/cover.jpg", "Music/Artist/Album/cover.jpg"),
    ]


def test_archive_entry_without_audio_is_reported(tmp_path: Path) -> None:
    folder = tmp_path / "demo"
    album = entry(archive="empty", file="Music/Empty")
    install_demo.install(folder, [album], lambda _: {"files": [{"name": "cover.jpg"}]})
    assert not (folder / "Music").exists()
    assert (folder / "LICENSES.md").exists()


def test_archive_cover_prefers_a_front_image_and_skips_thumbnails() -> None:
    metadata = {
        "files": [
            {"name": "01 Intro.mp3", "source": "original"},
            {"name": "back.png", "source": "original"},
            {"name": "Front Art.PNG", "source": "original"},
            {"name": "__ia_thumb.jpg", "source": "derivative"},
        ]
    }
    files = install_demo.files_to_download({"archive": "a", "file": "Music/A"}, lambda _: metadata)
    assert files[-1] == ("https://archive.org/download/a/Front%20Art.PNG", "Music/A/cover.png")
