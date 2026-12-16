"""What the cards and the detail screen get from the enrichment"""

from centro.core.models import MediaItem, MediaKind
from centro.ui.media_model import MediaListModel, describe, details, image_url

SINTEL = MediaItem(
    "m1",
    MediaKind.MOVIE,
    "Sintel",
    "/m/Sintel.mkv",
    2010,
    overview="Une jeune femme cherche son dragon.",
    poster="/cache/movie-45745.jpg",
    backdrop="/cache/movie-45745-backdrop.jpg",
    genres=("Animation", "Fantastique"),
    runtime=15,
    cast=("Halina Reijn", "Thom Hoffman"),
)
TRACK = MediaItem(
    "t1",
    MediaKind.TRACK,
    "Corncob",
    "/music/corncob.mp3",
    artist="Kevin MacLeod",
    album="Jazz Sampler",
    poster="/cache/my covers/cover-1.jpg",
)


def test_a_track_shows_its_artist_and_album() -> None:
    assert describe(TRACK) == "Kevin MacLeod, Jazz Sampler"
    assert describe(MediaItem("t2", MediaKind.TRACK, "X", "/x.mp3")) == "Morceau"


def test_details_join_genres_and_runtime() -> None:
    assert details(SINTEL) == "Animation · Fantastique · 15 min"
    assert details(TRACK) == ""


def test_pictures_are_given_as_file_addresses() -> None:
    assert image_url("/cache/movie-45745.jpg") == "file:///cache/movie-45745.jpg"
    assert image_url(None) == ""


def test_cards_get_the_poster_role() -> None:
    model = MediaListModel([SINTEL, MediaItem("m2", MediaKind.MOVIE, "X", "/x.mkv")])
    assert model.data(model.index(0), MediaListModel.PosterRole) == "file:///cache/movie-45745.jpg"
    assert model.data(model.index(1), MediaListModel.PosterRole) == ""


def test_the_detail_screen_gets_every_tmdb_field() -> None:
    movie = MediaListModel([SINTEL]).get(0)
    assert movie["backdrop"] == "file:///cache/movie-45745-backdrop.jpg"
    assert movie["overview"] == "Une jeune femme cherche son dragon."
    assert movie["details"] == "Animation · Fantastique · 15 min"
    assert movie["cast"] == "Halina Reijn, Thom Hoffman"
    assert movie["fromTmdb"] is True


def test_a_track_cover_is_not_credited_to_tmdb() -> None:
    track = MediaListModel([TRACK]).get(0)
    assert track["poster"].startswith("file:///cache/my")
    assert track["fromTmdb"] is False
