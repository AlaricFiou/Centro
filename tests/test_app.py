import os
import subprocess
import sys
from pathlib import Path

import pytest

from centro import __version__
from centro.app import open_library, parse_args


def run_centro(*args: str, data_dir: Path) -> subprocess.CompletedProcess:
    # The database goes in a temporary folder so tests never touch the real one
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "CENTRO_DATA_DIR": str(data_dir)}
    return subprocess.run(
        [sys.executable, "-m", "centro", *args], capture_output=True, text=True, env=env, timeout=60
    )


def test_version_flag(tmp_path: Path):
    result = run_centro("--version", data_dir=tmp_path)
    assert result.returncode == 0
    assert __version__ in result.stdout


def test_parse_args_defaults(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("CENTRO_MEDIA_DIR", raising=False)
    args = parse_args([])
    assert not args.windowed and not args.smoke_test
    assert args.media_dir == "demo-media"


def test_media_dir_comes_from_the_environment(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("CENTRO_MEDIA_DIR", "/srv/films")
    assert parse_args([]).media_dir == "/srv/films"
    assert parse_args(["--media-dir", "/mnt/nas"]).media_dir == "/mnt/nas"


def test_open_library_scans_the_media_folder(tmp_path: Path):
    media = tmp_path / "media"
    media.mkdir()
    (media / "Sintel (2010).mkv").write_bytes(b"x")
    library = open_library(tmp_path / "centro.db", media)
    assert [item.title for item in library.list_items()] == ["Sintel"]


def test_open_library_keeps_data_between_launches(tmp_path: Path):
    media = tmp_path / "media"
    media.mkdir()
    (media / "Sintel (2010).mkv").write_bytes(b"x")
    first = open_library(tmp_path / "centro.db", media)
    sintel = first.list_items()[0]
    first.set_resume_position(sintel.id, 42.0)
    again = open_library(tmp_path / "centro.db", media)
    assert again.list_sources() == first.list_sources()
    assert again.get_resume_position(sintel.id) == 42.0


def test_a_missing_media_folder_gives_an_empty_library(tmp_path: Path):
    library = open_library(tmp_path / "centro.db", tmp_path / "nowhere")
    assert library.list_items() == []


@pytest.mark.filterwarnings("ignore")
def test_ui_starts_and_exits_headless(tmp_path: Path):
    result = run_centro(
        "--windowed", "--smoke-test", "--media-dir", str(tmp_path / "media"), data_dir=tmp_path
    )
    assert result.returncode == 0, result.stderr
