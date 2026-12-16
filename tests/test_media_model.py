from centro.core.models import MediaItem, MediaKind
from centro.ui.catalog import CatalogData
from centro.ui.home import HomeData
from centro.ui.media_model import MediaListModel, describe

MOVIE = MediaItem("m1", MediaKind.MOVIE, "Sintel", "/m/Sintel.mkv", 2010)
EPISODE = MediaItem("e1", MediaKind.EPISODE, "Pilot", "/m/e.mkv", None, "Demo", 1, 2)


def test_describe_movie() -> None:
    assert describe(MOVIE) == "Film, 2010"


def test_describe_movie_without_year() -> None:
    assert describe(MediaItem("m2", MediaKind.MOVIE, "X", "/m/x.mkv")) == "Film"


def test_describe_episode() -> None:
    assert describe(EPISODE) == "Demo, saison 1, épisode 2"


def test_model_exposes_roles() -> None:
    model = MediaListModel([MOVIE, EPISODE])
    first = model.index(0)
    assert model.rowCount() == 2
    assert model.data(first, MediaListModel.TitleRole) == "Sintel"
    assert model.data(first, MediaListModel.SubtitleRole) == "Film, 2010"
    names = {bytes(name).decode() for name in model.roleNames().values()}
    assert names == {"itemId", "title", "subtitle", "kind", "watched", "poster"}


def test_set_items_replaces_content() -> None:
    model = MediaListModel([MOVIE])
    model.set_items([MOVIE, EPISODE])
    assert model.rowCount() == 2


class _Library:
    def list_items(self, kind: MediaKind | None = None) -> list[MediaItem]:
        return [i for i in (MOVIE, EPISODE) if kind is None or i.kind == kind]

    def get_resume_position(self, item_id: str) -> float:
        return 42.0 if item_id == "m1" else 0.0

    def recently_added(self) -> list[MediaItem]:
        return self.list_items()


def test_get_returns_the_fields_used_by_the_detail_screen() -> None:
    model = MediaListModel([MOVIE])
    assert model.get(0) == {
        "itemId": "m1",
        "title": "Sintel",
        "subtitle": "Film, 2010",
        "kind": "movie",
        "year": 2010,
        "watched": False,
        "poster": "",
        "backdrop": "",
        "overview": "",
        "details": "",
        "cast": "",
        "fromTmdb": False,
    }
    assert model.get(5) == {}


def test_catalog_only_lists_movies() -> None:
    assert CatalogData(_Library()).movies.rowCount() == 1


def test_home_rows() -> None:
    home = HomeData(_Library())
    assert home.resume.rowCount() == 1
    assert home.recent.rowCount() == 2
