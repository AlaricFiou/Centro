import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "install_demo.py"
_spec = importlib.util.spec_from_file_location("install_demo", SCRIPT)
install_demo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(install_demo)


def entry(url: str, file: str) -> dict[str, str]:
    return {
        "url": url,
        "file": file,
        "title": "Sintel (2010)",
        "author": "Blender Foundation",
        "license": "CC BY 3.0",
        "license_url": "https://creativecommons.org/licenses/by/3.0/",
        "source": "https://durian.blender.org",
    }


def test_the_real_manifest_is_complete_and_has_no_duplicates() -> None:
    entries = install_demo.load_manifest()
    files = [e["file"] for e in entries]
    assert len(files) == len(set(files))


def test_an_entry_without_license_is_refused(tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.json"
    manifest.write_text('[{"url": "x", "file": "a.mkv", "title": "A"}]', encoding="utf-8")
    with pytest.raises(ValueError, match="license"):
        install_demo.load_manifest(manifest)


def test_install_downloads_skips_existing_and_writes_licenses(tmp_path: Path) -> None:
    source = tmp_path / "source.mkv"
    source.write_bytes(b"video")
    folder = tmp_path / "demo"
    entries = [entry(source.as_uri(), "Show/Season 1/S01E01.mkv")]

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
    entries = [entry((tmp_path / "missing.mkv").as_uri(), "a.mkv"), entry(good.as_uri(), "b.mkv")]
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

    url = install_demo.resolve_url({"peertube": "abc"}, fetch)
    assert url == "720.mp4"
    assert asked == ["https://video.blender.org/api/v1/videos/abc"]


def test_peertube_entry_falls_back_to_the_smallest_file() -> None:
    video = {"files": [{"resolution": {"id": 2160}, "fileDownloadUrl": "4k.mp4"}]}
    assert install_demo.resolve_url({"peertube": "abc"}, lambda _: video) == "4k.mp4"


def test_an_entry_needs_a_url_or_a_peertube_id(tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.json"
    fields = '"file": "a.mkv", "title": "A", "author": "B", "license": "CC BY 3.0"'
    manifest.write_text(f'[{{{fields}, "license_url": "u", "source": "s"}}]', encoding="utf-8")
    with pytest.raises(ValueError, match="url or peertube"):
        install_demo.load_manifest(manifest)
