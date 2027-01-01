from types import SimpleNamespace

from centro.core.models import MediaKind
from centro.remote.library_view import browse


def _item(id, kind, title, path="/m/x", show=None, season=None, episode=None):
    return SimpleNamespace(
        id=id, kind=kind, title=title, path=path, show_title=show, season=season, episode=episode
    )


ITEMS = [
    _item("1", MediaKind.MOVIE, "Éléphants Dream"),
    _item("2", MediaKind.MOVIE, "Sintel"),
    _item("3", MediaKind.EPISODE, "Épisode 2", show="Caminandes", season=1, episode=2),
    _item("4", MediaKind.EPISODE, "Épisode 1", show="Caminandes", season=1, episode=1),
    _item("5", MediaKind.TRACK, "Acid Jazz", path="/m/Music/Jazz Sampler/a.mp3"),
]


def test_filters_by_kind_and_ignores_case_and_accents() -> None:
    assert [r["id"] for r in browse(ITEMS, "elephants", "movie")] == ["1"]
    assert [r["id"] for r in browse(ITEMS, kind="track")] == ["5"]


def test_episodes_are_found_by_series_and_sorted() -> None:
    rows = browse(ITEMS, "caminandes", "episode")
    assert [r["id"] for r in rows] == ["4", "3"]
    assert rows[0]["subtitle"] == "Caminandes S01E01"


def test_a_track_shows_its_album() -> None:
    assert browse(ITEMS, "jazz")[0]["subtitle"] == "Jazz Sampler"
