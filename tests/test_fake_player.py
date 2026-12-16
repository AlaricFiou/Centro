from centro.player.base import PlaybackStatus
from centro.player.fake import FAKE_DURATION, FakePlayer


def test_play_pause_resume_stop():
    p = FakePlayer()
    p.play("/media/a.mp4", start=10)
    assert (p.state.status, p.state.position) == (PlaybackStatus.PLAYING, 10)
    p.pause()
    assert p.state.status == PlaybackStatus.PAUSED
    p.resume()
    assert p.state.status == PlaybackStatus.PLAYING
    p.stop()
    assert p.state.status == PlaybackStatus.STOPPED and p.state.path is None


def test_seek_is_clamped_to_media_bounds():
    p = FakePlayer()
    p.play("/media/a.mp4", start=5)
    p.seek(-100)
    assert p.state.position == 0
    p.seek(FAKE_DURATION * 2)
    assert p.state.position == FAKE_DURATION


def test_seek_while_stopped_does_nothing():
    p = FakePlayer()
    p.seek(30)
    assert p.state.position == 0


def test_volume_is_clamped():
    p = FakePlayer()
    p.set_volume(150)
    assert p.state.volume == 100
    p.set_volume(-5)
    assert p.state.volume == 0


def test_subscribers_are_notified_until_they_unsubscribe():
    p = FakePlayer()
    seen = []
    unsubscribe = p.subscribe(seen.append)
    p.play("/media/a.mp4")
    unsubscribe()
    p.pause()
    assert len(seen) == 1 and seen[0].status == PlaybackStatus.PLAYING


def test_finish_sets_ended_at_the_end_and_ignores_seek():
    p = FakePlayer()
    p.play("/media/a.mp4")
    p.finish()
    assert p.state.status == PlaybackStatus.ENDED and p.state.position == FAKE_DURATION
    p.seek(-60)
    assert p.state.position == FAKE_DURATION


def test_fail_sets_error_message_and_play_clears_it():
    p = FakePlayer()
    p.play("/media/a.mp4")
    p.fail("cannot open file")
    assert p.state.status == PlaybackStatus.ERROR and p.state.error == "cannot open file"
    p.play("/media/b.mp4")
    assert p.state.status == PlaybackStatus.PLAYING and p.state.error is None


def test_stop_clears_ended_and_error():
    p = FakePlayer()
    p.play("/media/a.mp4")
    p.fail("boom")
    p.stop()
    assert p.state.status == PlaybackStatus.STOPPED and p.state.error is None
