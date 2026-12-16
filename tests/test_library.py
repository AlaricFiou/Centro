import os
from pathlib import Path

import pytest

from centro.core.database import Database
from centro.core.library import SqliteLibraryService
from centro.core.models import MediaKind, ScanReport


def make_file(path: Path, content: bytes = b"data") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


@pytest.fixture
def media(tmp_path: Path) -> Path:
    root = tmp_path / "media"
    make_file(root / "Sintel (2010).mkv")
    make_file(root / "Big.Buck.Bunny.2008.1080p.mp4")
    make_file(root / "Pioneer One" / "Season 1" / "S01E02.mkv")
    make_file(root / "Pioneer One" / "Season 1" / "S01E01.mkv")
    make_file(root / "music" / "opening_theme.flac")
    make_file(root / "notes.txt")
    return root


@pytest.fixture
def library() -> SqliteLibraryService:
    return SqliteLibraryService(Database())


def test_first_scan_adds_every_media_file(library: SqliteLibraryService, media: Path) -> None:
    library.add_source(str(media))
    assert library.scan() == ScanReport(added=5)
    movies = [(m.title, m.year) for m in library.list_items(MediaKind.MOVIE)]
    assert movies == [("Big Buck Bunny", 2008), ("Sintel", 2010)]
    assert [m.title for m in library.list_items(MediaKind.TRACK)] == ["opening theme"]


def test_second_scan_without_changes_does_nothing(
    library: SqliteLibraryService, media: Path
) -> None:
    library.add_source(str(media))
    library.scan()
    assert library.scan() == ScanReport()


def test_scan_finds_added_modified_and_removed_files(
    library: SqliteLibraryService, media: Path
) -> None:
    library.add_source(str(media))
    library.scan()
    make_file(media / "Tears of Steel (2012).webm")
    make_file(media / "Sintel (2010).mkv", b"a longer content")
    (media / "Big.Buck.Bunny.2008.1080p.mp4").unlink()
    assert library.scan() == ScanReport(added=1, modified=1, removed=1)
    titles = [m.title for m in library.list_items(MediaKind.MOVIE)]
    assert titles == ["Sintel", "Tears of Steel"]


def test_a_modified_file_keeps_watched_and_resume(
    library: SqliteLibraryService, media: Path
) -> None:
    library.add_source(str(media))
    library.scan()
    sintel = library.search("sintel")[0]
    library.set_watched(sintel.id, True)
    library.set_resume_position(sintel.id, 600.0)
    path = media / "Sintel (2010).mkv"
    os.utime(path, (1_000_000, 1_000_000))
    assert library.scan() == ScanReport(modified=1)
    assert library.get(sintel.id).watched is True
    assert library.get_resume_position(sintel.id) == 600.0


def test_unreachable_folder_does_not_empty_the_library(
    library: SqliteLibraryService, media: Path, tmp_path: Path
) -> None:
    library.add_source(str(media))
    library.scan()
    media.rename(tmp_path / "unplugged")
    assert library.scan() == ScanReport()
    assert len(library.list_items()) == 5


def test_episodes_are_grouped_by_show_and_sorted(
    library: SqliteLibraryService, media: Path
) -> None:
    library.add_source(str(media))
    library.scan()
    episodes = library.episodes("pioneer one")
    assert [(e.season, e.episode) for e in episodes] == [(1, 1), (1, 2)]
    assert episodes[0].title == "Épisode 1"


def test_search_looks_in_titles_and_show_names(library: SqliteLibraryService, media: Path) -> None:
    library.add_source(str(media))
    library.scan()
    assert [m.title for m in library.search("bunny")] == ["Big Buck Bunny"]
    assert len(library.search("pioneer")) == 2


def test_scan_one_source_or_an_unknown_one(
    library: SqliteLibraryService, media: Path, tmp_path: Path
) -> None:
    films = library.add_source(str(media))
    other = library.add_source(str(tmp_path / "empty"))
    assert library.scan(other.id) == ScanReport()
    assert library.scan(films.id).added == 5
    with pytest.raises(KeyError):
        library.scan("unknown")


def test_recently_added_and_sources(library: SqliteLibraryService, media: Path) -> None:
    source = library.add_source(str(media))
    assert library.list_sources() == [source]
    library.scan()
    assert len(library.recently_added(3)) == 3
