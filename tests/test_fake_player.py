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
