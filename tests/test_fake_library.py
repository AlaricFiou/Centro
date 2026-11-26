from centro.core.fake import FakeLibraryService
from centro.core.models import MediaKind


def test_list_items_filters_by_kind_and_sorts_by_title():
    movies = FakeLibraryService().list_items(MediaKind.MOVIE)
    assert [m.title for m in movies] == ["Big Buck Bunny", "Sintel", "Tears of Steel"]


def test_search_is_case_insensitive():
    assert [i.id for i in FakeLibraryService().search("sINT")] == ["m2"]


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
