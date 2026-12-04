"""MpvPlayer tests with a fake mpv: no libmpv, no screen, no sound needed."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from centro.player.base import PlaybackStatus
from centro.player.mpv import MpvPlayer


class FakeMpv:
    """Records what MpvPlayer asks, and lets tests play mpv's role (`emit`, `end_file`)."""

    def __init__(self, **options: Any) -> None:
        self.options = options
        self.pause = False
        self.volume = 100
        self.loaded: list[tuple[str, dict[str, str]]] = []
        self.seeks: list[tuple[float, str]] = []
        self.stopped = False
        self.terminated = False
        self._observers: dict[str, Any] = {}
        self._event_handlers: dict[str, Any] = {}

    # API used by MpvPlayer
    def observe_property(self, name: str, handler: Any) -> None:
        self._observers[name] = handler

    def event_callback(self, event_type: str) -> Any:
        def register(handler: Any) -> Any:
            self._event_handlers[event_type] = handler
            return handler

        return register

    def loadfile(self, path: str, **options: str) -> None:
        self.loaded.append((path, options))

    def seek(self, amount: float, reference: str = "relative") -> None:
        self.seeks.append((amount, reference))

    def stop(self) -> None:
        self.stopped = True

    def terminate(self) -> None:
        self.terminated = True

    # Helpers for the tests: pretend to be mpv
    def emit(self, name: str, value: Any) -> None:
        self._observers[name](name, value)

    def end_file(self, reason: int, error: int = 0) -> None:
        event = SimpleNamespace(data=SimpleNamespace(reason=reason, error=error))
        self._event_handlers["end-file"](event)

    def quit(self) -> None:
        """Like pressing "q" in the mpv window."""
        self._event_handlers["shutdown"](SimpleNamespace(data=None))


@pytest.fixture
def player() -> MpvPlayer:
    return MpvPlayer(mpv_factory=FakeMpv)


def fake(player: MpvPlayer) -> FakeMpv:
    return player._mpv


def test_play_loads_the_file_at_the_start_position(player: MpvPlayer) -> None:
    player.play("/media/sintel.mkv", start=42.0)
    assert fake(player).loaded == [("/media/sintel.mkv", {"start": "42.0"})]
    assert player.state.status == PlaybackStatus.PLAYING
    assert player.state.path == "/media/sintel.mkv"


def test_position_and_duration_come_from_mpv(player: MpvPlayer) -> None:
    player.play("/media/sintel.mkv")
    fake(player).emit("duration", 888.0)
    fake(player).emit("time-pos", 12.5)
    assert player.state.duration == 888.0
    assert player.state.position == 12.5


def test_pause_and_resume(player: MpvPlayer) -> None:
    player.play("/media/sintel.mkv")
    player.pause()
    assert fake(player).pause is True
    assert player.state.status == PlaybackStatus.PAUSED
    player.resume()
    assert fake(player).pause is False
    assert player.state.status == PlaybackStatus.PLAYING


def test_pause_from_mpv_keyboard_is_reflected(player: MpvPlayer) -> None:
    player.play("/media/sintel.mkv")
    fake(player).emit("pause", True)
    assert player.state.status == PlaybackStatus.PAUSED


def test_seek_is_relative_and_ignored_when_stopped(player: MpvPlayer) -> None:
    player.seek(10)
    assert fake(player).seeks == []
    player.play("/media/sintel.mkv")
    player.seek(-10)
    assert fake(player).seeks == [(-10, "relative")]


@pytest.mark.parametrize(("asked", "expected"), [(50, 50), (150, 100), (-5, 0)])
def test_volume_is_clamped(player: MpvPlayer, asked: int, expected: int) -> None:
    player.set_volume(asked)
    assert fake(player).volume == expected
    assert player.state.volume == expected


def test_end_of_file_sets_ended_and_ignores_the_automatic_pause(player: MpvPlayer) -> None:
    player.play("/media/sintel.mkv")
    fake(player).emit("duration", 888.0)
    fake(player).emit("eof-reached", True)
    fake(player).emit("pause", True)  # mpv pauses by itself on the last frame
    assert player.state.status == PlaybackStatus.ENDED
    assert player.state.position == 888.0


def test_unreadable_file_sets_error_and_play_clears_it(player: MpvPlayer) -> None:
    player.play("/media/broken.mkv")
    fake(player).end_file(reason=4, error=-13)
    assert player.state.status == PlaybackStatus.ERROR
    assert player.state.error is not None
    player.play("/media/sintel.mkv")
    assert player.state.status == PlaybackStatus.PLAYING
    assert player.state.error is None


def test_normal_end_file_is_not_an_error(player: MpvPlayer) -> None:
    player.play("/media/sintel.mkv")
    fake(player).end_file(reason=0)
    assert player.state.status == PlaybackStatus.PLAYING


def test_stop_resets_the_state(player: MpvPlayer) -> None:
    player.play("/media/sintel.mkv")
    player.stop()
    assert fake(player).stopped
    assert player.state.status == PlaybackStatus.STOPPED
    assert player.state.path is None


def test_subscribers_are_notified_until_they_unsubscribe(player: MpvPlayer) -> None:
    seen = []
    unsubscribe = player.subscribe(seen.append)
    player.play("/media/sintel.mkv")
    unsubscribe()
    player.pause()
    assert [s.status for s in seen] == [PlaybackStatus.PLAYING]


def test_close_terminates_mpv(player: MpvPlayer) -> None:
    player.close()
    assert fake(player).terminated


def test_quit_from_mpv_window_stops_without_crashing(player: MpvPlayer) -> None:
    player.play("/media/sintel.mkv")
    fake(player).quit()
    assert player.state.status == PlaybackStatus.STOPPED
    player.stop()  # must not send commands to the dead mpv
    assert not fake(player).stopped
    player.close()  # still frees libmpv
    assert fake(player).terminated
