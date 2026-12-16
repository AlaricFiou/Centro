"""TMDB enrichment tests: the API and the downloads are fakes, no network is used"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

from centro.core.database import _SCHEMA, Database
from centro.core.enrichment import EnrichReport, enrich
from centro.core.models import MediaItem, MediaKind
from centro.core.tmdb import TmdbClient

SINTEL = MediaItem("m1", MediaKind.MOVIE, "sintel", "/films/sintel_2010_FINAL.mp4", 2010)
UNKNOWN = MediaItem("m2", MediaKind.MOVIE, "bbb sunflower", "/films/bbb_sunflower.mp4")
EP1 = MediaItem("e1", MediaKind.EPISODE, "Épisode 1", "/s/S01E01.mkv", None, "Caminandes", 1, 1)
EP2 = MediaItem("e2", MediaKind.EPISODE, "Épisode 2", "/s/S01E02.mkv", None, "Caminandes", 1, 2)
TRACK = MediaItem("t1", MediaKind.TRACK, "Corncob", "/music/corncob.mp3")

MOVIE_RESULTS = {
    "sintel": {
        "results": [
            {
                "id": 45745,
                "title": "Sintel",
                "release_date": "2010-09-27",
                "overview": "A girl looks for her dragon.",
                "poster_path": "/sintel.jpg",
            }
        ]
    }
}
# Like the real TMDB: the 2019 short is not found with its year, only famous movies come up
MOVIE_RESULTS["Spring"] = {
    "results": [
        {"id": 1, "title": "Spring Breakers", "release_date": "2013-03-22"},
        {"id": 2, "title": "Spring", "release_date": "2014-09-08"},
    ]
}
MOVIE_RESULTS["Coffee Run"] = {
    "results": [
        {"id": 3, "title": "Coffee Run Cafe", "release_date": "2020-01-01"},
        {"id": 4, "title": "Coffee Run", "release_date": "2020-05-29"},
    ]
}
SHOW_RESULTS = {
    "Caminandes": {
        "results": [
            {
                "id": 65045,
                "name": "Caminandes",
                "first_air_date": "2013-02-09",
                "overview": "A llama in Patagonia.",
                "poster_path": "/llama.jpg",
            }
        ]
    }
}


DETAILS = {
    45745: {
        "runtime": 15,
        "backdrop_path": "/sintel-back.jpg",
        "genres": [{"id": 16, "name": "Animation"}, {"id": 14, "name": "Fantastique"}],
        "credits": {"cast": [{"name": f"Actor {n}"} for n in range(8)]},
    },
    65045: {
        "episode_run_time": [3],
        "genres": [{"id": 35, "name": "Comédie"}],
        "credits": {"cast": []},
    },
}


class FakeTmdb:
    """Answers like the TMDB API and records every request"""

    def __init__(self) -> None:
        self.requests: list[tuple[str, dict[str, list[str]]]] = []
        self.offline = False

    def __call__(self, url: str) -> dict:
        if self.offline:
            raise OSError("no network")
        parsed = urlparse(url)
        params = parse_qs(parsed.query)
        self.requests.append((parsed.path, params))
        if "/search/" not in parsed.path:
            # Details of one movie or show: /3/movie/45745 or /3/tv/65045
            return DETAILS.get(int(parsed.path.rsplit("/", 1)[1]), {})
        query = params["query"][0]
        table = MOVIE_RESULTS if parsed.path.endswith("/movie") else SHOW_RESULTS
        found = {key.lower(): value for key, value in table.items()}.get(query.lower())
        results = (found or {"results": []})["results"]
        # Like TMDB, a year filter only keeps the movies released that year
        if "year" in params:
            results = [r for r in results if r["release_date"].startswith(params["year"][0])]
        return {"results": results}


@pytest.fixture
def db() -> Database:
    database = Database()
    source = database.add_source("/media").id
    for item in (SINTEL, UNKNOWN, EP1, EP2, TRACK):
        database.save_media(item, source, size=1, mtime=1.0)
    return database


@pytest.fixture
def tmdb() -> FakeTmdb:
    return FakeTmdb()


def fake_download(url: str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(url)


def run(db: Database, tmdb: FakeTmdb, cache: Path):
    return enrich(db, TmdbClient("key", fetch_json=tmdb), cache, fake_download)


def test_movies_get_the_tmdb_title_year_summary_and_poster(
    db: Database, tmdb: FakeTmdb, tmp_path: Path
) -> None:
    run(db, tmdb, tmp_path)
    sintel = db.get_media("m1")
    assert (sintel.title, sintel.year) == ("Sintel", 2010)
    assert sintel.overview == "A girl looks for her dragon."
    assert Path(sintel.poster).read_text() == "https://image.tmdb.org/t/p/w500/sintel.jpg"


def test_episodes_get_the_show_poster_with_one_search_per_show(
    db: Database, tmdb: FakeTmdb, tmp_path: Path
) -> None:
    run(db, tmdb, tmp_path)
    assert [path for path, _ in tmdb.requests].count("/3/search/tv") == 1
    episode = db.get_media("e2")
    assert episode.title == "Épisode 2"
    assert episode.overview == "A llama in Patagonia."
    assert episode.poster == db.get_media("e1").poster


def test_report_counts_and_a_track_without_cover_has_none(
    db: Database, tmdb: FakeTmdb, tmp_path: Path
) -> None:
    assert run(db, tmdb, tmp_path) == EnrichReport(enriched=3, not_found=1)
    assert db.get_media("t1").poster is None


def test_media_are_looked_up_only_once(db: Database, tmdb: FakeTmdb, tmp_path: Path) -> None:
    run(db, tmdb, tmp_path)
    tmdb.requests.clear()
    assert run(db, tmdb, tmp_path) == EnrichReport()
    assert tmdb.requests == []


def test_offline_keeps_the_library_and_retries_later(
    db: Database, tmdb: FakeTmdb, tmp_path: Path
) -> None:
    tmdb.offline = True
    assert run(db, tmdb, tmp_path) == EnrichReport(failed=4)
    assert db.get_media("m1").title == "sintel"
    tmdb.offline = False
    assert run(db, tmdb, tmp_path).enriched == 3


def test_a_movie_with_a_similar_title_is_not_taken(tmdb: FakeTmdb) -> None:
    client = TmdbClient("key", fetch_json=tmdb)
    # Neither Spring Breakers (other title) nor Spring 2014 (5 years away)
    assert client.search_movie("Spring", 2019) is None


def test_the_same_title_wins_over_the_first_result(tmdb: FakeTmdb) -> None:
    match = TmdbClient("key", fetch_json=tmdb).search_movie("coffee run")
    assert match is not None and match.tmdb_id == 4


def test_a_show_with_another_name_is_not_taken(tmdb: FakeTmdb) -> None:
    assert TmdbClient("key", fetch_json=tmdb).search_show("Caminandes 2") is None


def test_a_year_off_by_one_does_not_hide_the_movie(tmdb: FakeTmdb) -> None:
    # File names often carry the year of the DVD instead of the release
    client = TmdbClient("key", fetch_json=tmdb)
    match = client.search_movie("sintel", 2011)
    assert match is not None and match.tmdb_id == 45745
    searches = [params for _, params in tmdb.requests]
    assert searches[0]["year"] == ["2011"] and "year" not in searches[1]


def test_requests_carry_the_key_and_the_language(tmdb: FakeTmdb) -> None:
    TmdbClient("secret", fetch_json=tmdb).search_show("Caminandes")
    _, params = tmdb.requests[0]
    assert params["api_key"] == ["secret"] and params["language"] == ["fr-FR"]


def test_a_failed_poster_download_keeps_the_summary(
    db: Database, tmdb: FakeTmdb, tmp_path: Path
) -> None:
    def broken_download(url: str, target: Path) -> None:
        raise OSError("image server down")

    enrich(db, TmdbClient("key", fetch_json=tmdb), tmp_path, broken_download)
    sintel = db.get_media("m1")
    assert sintel.poster is None and sintel.overview == "A girl looks for her dragon."


def test_a_modified_file_is_enriched_again(db: Database, tmdb: FakeTmdb, tmp_path: Path) -> None:
    run(db, tmdb, tmp_path)
    source = db.list_sources()[0].id
    db.save_media(SINTEL, source, size=2, mtime=2.0)
    assert [m.id for m in db.media_to_enrich()] == ["m1"]


def test_an_old_database_is_migrated_without_losing_data(tmp_path: Path) -> None:
    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    conn.executescript(_SCHEMA)
    conn.execute("INSERT INTO source VALUES ('s1', '/media')")
    conn.execute(
        "INSERT INTO media (id, source_id, path, size, mtime, kind, title, added_at) "
        "VALUES ('m1', 's1', '/media/a.mkv', 1, 1.0, 'movie', 'A', 1.0)"
    )
    conn.execute("PRAGMA user_version = 1")
    conn.commit()
    conn.close()

    db = Database(path)
    assert db.get_media("m1").title == "A"
    assert [m.id for m in db.media_to_enrich()] == ["m1"]
    db.close()


def test_the_library_enriches_with_its_own_database(
    tmdb: FakeTmdb, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from centro.core import enrichment
    from centro.core.library import SqliteLibraryService

    monkeypatch.setattr(enrichment, "_download", fake_download)
    monkeypatch.setenv("CENTRO_DATA_DIR", str(tmp_path))
    library = SqliteLibraryService(Database())
    films = tmp_path / "films"
    films.mkdir()
    (films / "sintel_2010_FINAL.mp4").write_bytes(b"x")
    library.add_source(str(films))
    library.scan()
    assert library.enrich(TmdbClient("key", fetch_json=tmdb)) == EnrichReport(enriched=1)
    sintel = library.list_items()[0]
    assert sintel.title == "Sintel"
    assert Path(sintel.poster).parent == tmp_path / "posters"


def test_movies_get_background_genres_runtime_and_main_actors(
    db: Database, tmdb: FakeTmdb, tmp_path: Path
) -> None:
    run(db, tmdb, tmp_path)
    sintel = db.get_media("m1")
    assert Path(sintel.backdrop).read_text() == "https://image.tmdb.org/t/p/w1280/sintel-back.jpg"
    assert sintel.genres == ("Animation", "Fantastique")
    assert sintel.runtime == 15
    assert sintel.cast == ("Actor 0", "Actor 1", "Actor 2", "Actor 3", "Actor 4")


def test_details_are_asked_with_credits_in_one_request(tmdb: FakeTmdb) -> None:
    client = TmdbClient("key", fetch_json=tmdb)
    client.with_details(client.search_movie("sintel", 2010), "movie")
    path, params = tmdb.requests[-1]
    assert path == "/3/movie/45745" and params["append_to_response"] == ["credits"]


def test_shows_use_the_episode_runtime_and_one_details_request(
    db: Database, tmdb: FakeTmdb, tmp_path: Path
) -> None:
    run(db, tmdb, tmp_path)
    episode = db.get_media("e1")
    assert (episode.runtime, episode.genres, episode.cast) == (3, ("Comédie",), ())
    assert [path for path, _ in tmdb.requests].count("/3/tv/65045") == 1


def test_a_track_gets_the_cover_image_of_its_folder(tmp_path: Path, tmdb: FakeTmdb) -> None:
    album = tmp_path / "Oddities"
    album.mkdir()
    (album / "cover.jpg").write_bytes(b"\xff\xd8 a jpeg")
    (album / "01 Anachronist.mp3").write_bytes(b"")
    (album / "02 Corncob.mp3").write_bytes(b"")
    db = Database()
    source = db.add_source(str(album)).id
    for n, name in enumerate(("01 Anachronist.mp3", "02 Corncob.mp3")):
        track = MediaItem(f"t{n}", MediaKind.TRACK, name, str(album / name))
        db.save_media(track, source, size=1, mtime=1.0)

    report = run(db, tmdb, tmp_path / "cache")
    assert report.covers == 2 and tmdb.requests == []
    first, second = db.get_media("t0").poster, db.get_media("t1").poster
    assert first == second and Path(first).read_bytes() == b"\xff\xd8 a jpeg"


def test_a_picture_inside_the_file_wins_over_the_folder(tmp_path: Path, tmdb: FakeTmdb) -> None:
    from mutagen.id3 import APIC, ID3

    song = tmp_path / "song.mp3"
    song.write_bytes(b"\x00" * 32)
    tags = ID3()
    tags.add(APIC(encoding=3, mime="image/png", type=3, desc="", data=b"\x89PNG inside"))
    tags.save(song)
    (tmp_path / "cover.jpg").write_bytes(b"folder image")
    db = Database()
    source = db.add_source(str(tmp_path)).id
    db.save_media(MediaItem("t1", MediaKind.TRACK, "song", str(song)), source, 1, 1.0)

    run(db, tmdb, tmp_path / "cache")
    cover = Path(db.get_media("t1").poster)
    assert cover.suffix == ".png" and cover.read_bytes() == b"\x89PNG inside"


def test_found_media_are_looked_up_again_after_the_upgrade(tmp_path: Path) -> None:
    path = tmp_path / "v3.db"
    db = Database(path)
    source = db.add_source("/media").id
    db.save_media(SINTEL, source, size=1, mtime=1.0)
    db.save_media(UNKNOWN, source, size=1, mtime=1.0)
    db.save_enrichment("m1", 45745, "Sintel", 2010, "A girl.", None)
    db.mark_enriched("m2")
    db.close()
    conn = sqlite3.connect(path)
    for column in ("backdrop", "genres", "runtime", "cast_names"):
        conn.execute(f"ALTER TABLE media DROP COLUMN {column}")
    conn.execute("PRAGMA user_version = 3")
    conn.commit()
    conn.close()

    upgraded = Database(path)
    # Sintel was found before, so it gets its new details. bbb was not found, it stays skipped
    assert [m.id for m in upgraded.media_to_enrich()] == ["m1"]
    upgraded.close()


def test_without_a_key_only_covers_are_done(db: Database, tmp_path: Path) -> None:
    assert enrich(db, None, tmp_path) == EnrichReport()
    # Movies stay waiting for a key, they are not marked as not found
    assert {m.id for m in db.media_to_enrich()} == {"m1", "m2", "e1", "e2"}
