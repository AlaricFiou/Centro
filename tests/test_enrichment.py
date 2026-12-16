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


def test_report_counts_and_music_is_left_for_musicbrainz(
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
