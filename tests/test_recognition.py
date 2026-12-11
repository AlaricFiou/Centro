import pytest

from centro.core.recognition import ParsedEpisode, ParsedMovie, parse_filename


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("Big.Buck.Bunny.2008.1080p.x264.mkv", ParsedMovie("Big Buck Bunny", 2008)),
        ("Sintel (2010).mp4", ParsedMovie("Sintel", 2010)),
        ("tears_of_steel_[2012].webm", ParsedMovie("tears of steel", 2012)),
        ("sintel_2010_FINAL.mkv", ParsedMovie("sintel", 2010)),
        ("bbb_sunflower_1080p_30fps_normal.mp4", ParsedMovie("bbb sunflower")),
        ("tears_of_steel_720p.mkv", ParsedMovie("tears of steel")),
        ("Cosmos.Laundromat.2015.WEB-DL.mkv", ParsedMovie("Cosmos Laundromat", 2015)),
        ("Sintel.2010.1920x1080.mkv", ParsedMovie("Sintel", 2010)),
        ("2001 A Space Odyssey (1968).mkv", ParsedMovie("2001 A Space Odyssey", 1968)),
        ("Blade Runner 2049 (2017).mkv", ParsedMovie("Blade Runner 2049", 2017)),
        ("Blade Runner 2049.mkv", ParsedMovie("Blade Runner 2049")),
        ("1917.mkv", ParsedMovie("1917")),
        ("Elephants Dream.mkv", ParsedMovie("Elephants Dream")),
        ("Night.of.the.Living.Dead.VOSTFR.avi", ParsedMovie("Night of the Living Dead")),
        ("/home/romain/films/Spring - 2019.mkv", ParsedMovie("Spring", 2019)),
    ],
)
def test_movies(path: str, expected: ParsedMovie) -> None:
    assert parse_filename(path) == expected


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("Pioneer.One.S01E02.mkv", ParsedEpisode("Pioneer One", 1, 2)),
        ("pioneer one s01e03 720p.mkv", ParsedEpisode("pioneer one", 1, 3)),
        ("Pioneer.One.S01.E05.mkv", ParsedEpisode("Pioneer One", 1, 5)),
        ("Pioneer One - 1x04.mkv", ParsedEpisode("Pioneer One", 1, 4)),
        ("The.Office.S02E03.Title.Of.Episode.mkv", ParsedEpisode("The Office", 2, 3)),
        ("Show_S10E101.mkv", ParsedEpisode("Show", 10, 101)),
        ("Pioneer.One.2010.S01E01.mkv", ParsedEpisode("Pioneer One", 1, 1)),
        ("/media/Pioneer One/S01E06.mkv", ParsedEpisode("Pioneer One", 1, 6)),
        ("/media/Pioneer One/Season 1/S01E07.mkv", ParsedEpisode("Pioneer One", 1, 7)),
        ("/media/Pioneer.One/Saison 2/2x01.mkv", ParsedEpisode("Pioneer One", 2, 1)),
        ("S01E02.mkv", ParsedEpisode("", 1, 2)),
    ],
)
def test_episodes(path: str, expected: ParsedEpisode) -> None:
    assert parse_filename(path) == expected
