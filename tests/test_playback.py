import pytest

from centro.core.models import MediaItem, MediaKind
from centro.player.base import PlaybackState, PlaybackStatus
from centro.ui.playback import PlaybackController

MOVIE = MediaItem("m1", MediaKind.MOVIE, "Sintel", "/m/Sintel.mkv", 2010)
EP1 = MediaItem("e1", MediaKind.EPISODE, "Épisode 1", "/s/e1.mkv", None, "Show", 1, 1)
EP2 = MediaItem("e2", MediaKind.EPISODE, "Épisode 2", "/s/e2.mkv", None, "Show", 1, 2)
EP3 = MediaItem("e3", MediaKind.EPISODE, "Épisode 3", "/s/e3.mkv", None, "Show", 1, 3)
SONG1 = MediaItem("t1", MediaKind.TRACK, "Corncob", "/a/01.mp3", album="Jazz", track_number=1)
SONG2 = MediaItem("t2", MediaKind.TRACK, "Vibe Ace", "/a/02.mp3", album="Jazz", track_number=2)
ITEMS = {i.id: i for i in (MOVIE, EP1, EP2, EP3, SONG1, SONG2)}
GROUPS = [[EP1, EP2, EP3], [SONG1, SONG2]]


class _Library:
    def __init__(self) -> None:
        self.resume: dict[str, float] = {}
        self.watched: dict[str, bool] = {}

    def get(self, item_id):
        return ITEMS.get(item_id)

    def get_resume_position(self, item_id):
        return self.resume.get(item_id, 0.0)

    def set_resume_position(self, item_id, seconds):
        self.resume[item_id] = seconds

    def set_watched(self, item_id, watched):
        self.watched[item_id] = watched

    def following(self, item_id):
        for group in GROUPS:
            ids = [i.id for i in group]
            if item_id in ids:
                return group[ids.index(item_id) + 1 :]
        return []


class _StubPlayer:
    def __init__(self) -> None:
        self.calls: list[tuple] = []
        self.callbacks: list = []
        self.broken = False

    def play(self, path, start=0.0):
        if self.broken:
            raise RuntimeError("mpv was closed")
        self.calls.append(("play", path, start))

    def pause(self):
        self.calls.append(("pause",))

    def resume(self):
        self.calls.append(("resume",))

    def seek(self, delta):
        self.calls.append(("seek", delta))

    def set_volume(self, volume):
        self.calls.append(("volume", volume))

    def stop(self):
        self.calls.append(("stop",))

    def subscribe(self, callback):
        self.callbacks.append(callback)
        return lambda: self.callbacks.remove(callback)

    def emit(self, **changes):
        state = PlaybackState(**changes)
        for callback in list(self.callbacks):
            callback(state)

    def plays(self):
        return [call[1] for call in self.calls if call[0] == "play"]


@pytest.fixture
def setup(qapp):
    library, player = _Library(), _StubPlayer()
    controller = PlaybackController(library, lambda: player)
    return library, player, controller


def test_play_starts_at_the_saved_position(setup) -> None:
    library, player, controller = setup
    library.resume["m1"] = 120.0
    controller.play("m1")
    assert player.calls == [("play", "/m/Sintel.mkv", 120.0)]


def test_unknown_item_is_ignored(setup) -> None:
    _, player, controller = setup
    controller.play("nope")
    assert player.calls == []


def test_position_is_saved_every_few_seconds(setup) -> None:
    library, player, controller = setup
    controller.play("m1")
    player.emit(status=PlaybackStatus.PLAYING, path="/m/Sintel.mkv", position=3.0)
    assert "m1" not in library.resume
    player.emit(status=PlaybackStatus.PLAYING, path="/m/Sintel.mkv", position=12.0)
    assert library.resume["m1"] == 12.0


def test_stop_saves_before_the_player_resets_its_position(setup) -> None:
    library, player, controller = setup
    controller.play("m1")
    player.emit(status=PlaybackStatus.PLAYING, path="/m/Sintel.mkv", position=8.0)
    player.emit(status=PlaybackStatus.PLAYING, path="/m/Sintel.mkv", position=11.0)
    assert library.resume["m1"] == 8.0
    controller.stop()
    assert library.resume["m1"] == 11.0


def test_end_resets_resume_and_marks_watched(setup) -> None:
    library, player, controller = setup
    library.resume["m1"] = 600.0
    controller.play("m1")
    player.emit(status=PlaybackStatus.ENDED, path="/m/Sintel.mkv", position=900.0, duration=900.0)
    assert library.resume["m1"] == 0.0
    assert library.watched["m1"] is True
    assert ("stop",) in player.calls


def test_missing_libmpv_is_reported(qapp) -> None:
    def no_libmpv():
        raise OSError("libmpv not found")

    controller = PlaybackController(_Library(), no_libmpv)
    controller.play("m1")
    assert "libmpv" in controller.error


def test_dead_player_is_replaced(qapp) -> None:
    dead, fresh = _StubPlayer(), _StubPlayer()
    dead.broken = True
    players = iter([dead, fresh])
    controller = PlaybackController(_Library(), lambda: next(players))
    controller.play("m1")
    assert fresh.calls == [("play", "/m/Sintel.mkv", 0.0)]


def test_state_changed_ignores_position_updates(setup) -> None:
    _, player, controller = setup
    emitted: list[int] = []
    controller.stateChanged.connect(lambda: emitted.append(1))
    controller.play("m1")
    player.emit(status=PlaybackStatus.PLAYING, path="/m/Sintel.mkv", position=1.0)
    count = len(emitted)
    player.emit(status=PlaybackStatus.PLAYING, path="/m/Sintel.mkv", position=2.0)
    assert len(emitted) == count


def test_the_next_episode_starts_when_one_ends(setup) -> None:
    library, player, controller = setup
    controller.play("e1")
    assert controller.upNext == "Épisode 2"
    player.emit(status=PlaybackStatus.ENDED, path="/s/e1.mkv", position=60.0, duration=60.0)
    assert player.plays() == ["/s/e1.mkv", "/s/e2.mkv"]
    assert ("stop",) not in player.calls  # same window, no flash back to the interface
    assert library.watched["e1"] is True
    assert controller.upNext == "Épisode 3"


def test_the_last_episode_goes_back_to_the_interface(setup) -> None:
    _, player, controller = setup
    controller.play("e3")
    assert controller.upNext == ""
    player.emit(status=PlaybackStatus.ENDED, path="/s/e3.mkv", position=60.0, duration=60.0)
    assert player.plays() == ["/s/e3.mkv"]
    assert ("stop",) in player.calls


def test_an_album_plays_track_after_track_from_the_start(setup) -> None:
    library, player, controller = setup
    library.resume["t2"] = 30.0  # music never resumes in the middle of a track
    controller.play("t1")
    player.emit(status=PlaybackStatus.ENDED, path="/a/01.mp3", position=90.0, duration=90.0)
    assert player.calls[-1] == ("play", "/a/02.mp3", 0.0)


def test_next_and_previous_move_in_the_queue(setup) -> None:
    library, player, controller = setup
    controller.play("e1")
    player.emit(status=PlaybackStatus.PLAYING, path="/s/e1.mkv", position=20.0)
    controller.next()
    assert player.plays()[-1] == "/s/e2.mkv"
    assert library.resume["e1"] == 20.0  # leaving an episode keeps its position
    controller.previous()
    assert player.calls[-1] == ("play", "/s/e1.mkv", 0.0)
    assert controller.upNext == "Épisode 2"


def test_next_and_previous_do_nothing_at_the_ends(setup) -> None:
    _, player, controller = setup
    controller.play("e3")
    controller.next()
    controller.previous()
    assert player.plays() == ["/s/e3.mkv"]


def test_a_movie_has_no_queue(setup) -> None:
    _, _, controller = setup
    controller.play("m1")
    assert controller.upNext == ""


class _TitledPlayer(_StubPlayer):
    def set_title(self, title):
        self.calls.append(("title", title))


def test_the_player_shows_the_show_and_episode_title(qapp) -> None:
    player = _TitledPlayer()
    controller = PlaybackController(_Library(), lambda: player)
    controller.play("e2")
    assert player.calls[0] == ("title", "Show · Épisode 2")


def test_next_asked_from_the_mpv_window_moves_in_the_queue(setup) -> None:
    _, player, controller = setup
    controller.play("t1")
    controller.request("next")  # from mpv's thread, delivered by a Qt signal
    assert player.plays()[-1] == "/a/02.mp3"
    controller.request("previous")
    assert player.plays()[-1] == "/a/01.mp3"


def test_the_volume_is_kept_for_the_next_mpv_window(qapp) -> None:
    first, second = _StubPlayer(), _StubPlayer()
    players = iter([first, second])
    controller = PlaybackController(_Library(), lambda: next(players))
    controller.play("m1")
    first.emit(status=PlaybackStatus.PLAYING, path="/m/Sintel.mkv", volume=40)
    first.emit(status=PlaybackStatus.STOPPED)  # window closed: the player is dropped
    controller.play("m1")
    assert second.calls[0] == ("volume", 40)
