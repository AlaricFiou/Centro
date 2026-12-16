from pathlib import Path

import pytest

from centro.core.database import Database, FileState, default_path
from centro.core.models import MediaItem, MediaKind

SINTEL = MediaItem("m1", MediaKind.MOVIE, "Sintel", "/films/Sintel.2010.mkv", 2010)
BUNNY = MediaItem("m2", MediaKind.MOVIE, "big buck bunny", "/films/bbb.mp4", 2008)
PILOT = MediaItem("e1", MediaKind.EPISODE, "Pilot", "/series/S01E01.mkv", None, "Demo", 1, 1)


@pytest.fixture
def db() -> Database:
    return Database()


@pytest.fixture
def source_id(db: Database) -> str:
    return db.add_source("/films").id


def test_add_source_twice_returns_the_same_source(db: Database) -> None:
    first = db.add_source("/films")
    second = db.add_source("/music")
    assert db.add_source("/films") == first
    assert db.list_sources() == [first, second]
    assert db.get_source(first.id) == first
    assert db.get_source("unknown") is None


def test_save_and_read_media(db: Database, source_id: str) -> None:
    db.save_media(PILOT, source_id, size=100, mtime=1.0)
    assert db.get_media("e1") == PILOT
    assert db.get_media("unknown") is None


def test_list_media_filters_by_kind_and_sorts_by_title(db: Database, source_id: str) -> None:
    for item in (SINTEL, BUNNY, PILOT):
        db.save_media(item, source_id, size=100, mtime=1.0)
    assert [m.title for m in db.list_media()] == ["big buck bunny", "Pilot", "Sintel"]
    assert [m.title for m in db.list_media(MediaKind.MOVIE)] == ["big buck bunny", "Sintel"]


def test_saving_again_updates_the_file_but_keeps_the_viewing_state(
    db: Database, source_id: str
) -> None:
    db.save_media(SINTEL, source_id, size=100, mtime=1.0)
    db.set_watched("m1", True)
    db.set_resume_position("m1", 600.0)
    db.save_media(SINTEL, source_id, size=200, mtime=2.0)
    assert db.files_of_source(source_id)["/films/Sintel.2010.mkv"] == FileState("m1", 200, 2.0)
    assert db.get_media("m1").watched is True
    assert db.get_resume_position("m1") == 600.0


def test_files_of_source_only_lists_that_source(db: Database, source_id: str) -> None:
    other = db.add_source("/series").id
    db.save_media(SINTEL, source_id, size=100, mtime=1.0)
    db.save_media(PILOT, other, size=50, mtime=3.0)
    assert db.files_of_source(source_id) == {"/films/Sintel.2010.mkv": FileState("m1", 100, 1.0)}


def test_delete_media(db: Database, source_id: str) -> None:
    db.save_media(SINTEL, source_id, size=100, mtime=1.0)
    db.save_media(BUNNY, source_id, size=100, mtime=1.0)
    db.delete_media(["m1"])
    assert [m.id for m in db.list_media()] == ["m2"]


def test_removing_a_source_removes_its_media(db: Database, source_id: str) -> None:
    db.save_media(SINTEL, source_id, size=100, mtime=1.0)
    db.remove_source(source_id)
    assert db.list_sources() == []
    assert db.list_media() == []


def test_recently_added_comes_newest_first(db: Database, source_id: str) -> None:
    db.save_media(SINTEL, source_id, size=100, mtime=1.0)
    db.save_media(BUNNY, source_id, size=100, mtime=1.0)
    assert [m.id for m in db.recently_added(1)] == ["m2"]


def test_resume_position_defaults_to_zero(db: Database, source_id: str) -> None:
    db.save_media(SINTEL, source_id, size=100, mtime=1.0)
    assert db.get_resume_position("m1") == 0.0
    assert db.get_resume_position("unknown") == 0.0


def test_data_is_kept_after_reopening(tmp_path: Path) -> None:
    path = tmp_path / "data" / "centro.db"
    db = Database(path)
    source = db.add_source("/films")
    db.save_media(SINTEL, source.id, size=100, mtime=1.0)
    db.close()
    reopened = Database(path)
    assert reopened.list_sources() == [source]
    assert reopened.get_media("m1") == SINTEL
    reopened.close()


def test_default_path_uses_centro_data_dir(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CENTRO_DATA_DIR", "/tmp/centro-test")
    assert default_path() == Path("/tmp/centro-test/centro.db")
