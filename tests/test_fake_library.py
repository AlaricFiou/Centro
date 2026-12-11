import pytest

from centro.core.fake import FakeLibraryService
from centro.core.models import MediaKind, ScanReport


def test_list_items_filters_by_kind_and_sorts_by_title():
    movies = FakeLibraryService().list_items(MediaKind.MOVIE)
    titles = [m.title for m in movies]
    assert {m.kind for m in movies} == {MediaKind.MOVIE}
    assert titles == sorted(titles, key=str.lower)


def test_search_is_case_insensitive():
    assert [i.id for i in FakeLibraryService().search("rEvEnGe")] == ["m3"]


def test_get_unknown_item_returns_none():
    assert FakeLibraryService().get("nope") is None


def test_watched_flag_round_trip():
    lib = FakeLibraryService()
    lib.set_watched("m1", True)
    assert lib.get("m1").watched is True


def test_resume_position_defaults_to_zero_then_remembers():
    lib = FakeLibraryService()
    assert lib.get_resume_position("m1") == 0.0
    lib.set_resume_position("m1", 42.5)
    assert lib.get_resume_position("m1") == 42.5


def test_episodes_are_sorted_by_season_then_episode_number():
    episodes = FakeLibraryService().episodes("demo")  # case-insensitive
    assert [(e.season, e.episode) for e in episodes] == [(1, 1), (1, 2), (1, 10), (2, 1)]


def test_episodes_of_unknown_show_is_empty():
    assert FakeLibraryService().episodes("Nope") == []


def test_add_source_is_idempotent_and_listed_in_order():
    lib = FakeLibraryService()
    first = lib.add_source("/media")
    second = lib.add_source("/music")
    assert lib.add_source("/media") == first
    assert lib.list_sources() == [first, second]


def test_scan_reports_changes_then_nothing():
    lib = FakeLibraryService()
    source = lib.add_source("/media")
    assert lib.scan(source.id).added > 0
    assert lib.scan(source.id) == ScanReport()


def test_scan_all_sources_and_unknown_source():
    lib = FakeLibraryService()
    lib.add_source("/media")
    assert lib.scan().added > 0
    with pytest.raises(KeyError):
        lib.scan("nope")
