"""Player based on libmpv that implements PlayerService"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import replace
from typing import Any

from centro.player.base import PlaybackState, PlaybackStatus

# Error code sent by mpv when a file cannot be played
_END_FILE_ERROR = 4

# Shows the control bar of mpv: buttons, progress bar and time
_SHOW = "script-message-to osc osc-show"
_VOLUME = 'show-text "Volume ${volume} %"'

# What the keys do in the mpv window. Each action shows the control bar and a short message
_KEYS = (
    ("SPACE", f'cycle pause; {_SHOW}; show-text "${{?pause==yes:Pause}}${{?pause==no:Lecture}}"'),
    ("ENTER", f'cycle pause; {_SHOW}; show-text "${{?pause==yes:Pause}}${{?pause==no:Lecture}}"'),
    (
        "PLAYPAUSE",
        f'cycle pause; {_SHOW}; show-text "${{?pause==yes:Pause}}${{?pause==no:Lecture}}"',
    ),
    ("LEFT", f'seek -10; {_SHOW}; show-text "-10 s"'),
    ("RIGHT", f'seek 10; {_SHOW}; show-text "+10 s"'),
    ("UP", f"add volume 5; {_SHOW}; {_VOLUME}"),
    ("DOWN", f"add volume -5; {_SHOW}; {_VOLUME}"),
    ("VOLUME_UP", f"add volume 5; {_SHOW}; {_VOLUME}"),
    ("VOLUME_DOWN", f"add volume -5; {_SHOW}; {_VOLUME}"),
    # Next and previous are asked to Centro, which knows the queue
    ("PGDWN", "script-message centro next"),
    ("PGUP", "script-message centro previous"),
    ("NEXT", "script-message centro next"),
    ("PREV", "script-message centro previous"),
    ("n", "script-message centro next"),
    ("p", "script-message centro previous"),
    ("TAB", _SHOW),
    ("ESC", "quit"),
    ("BS", "quit"),
)

# The control bar of mpv (OSC) at the bottom, with big buttons readable from the sofa.
# It appears when a key is pressed or the mouse moves, and hides after 3 seconds
_OSD_OPTIONS = {
    "osc": True,
    "script_opts": ",".join(
        (
            "osc-layout=bottombar",
            "osc-visibility=auto",
            "osc-hidetimeout=3000",
            "osc-scalewindowed=1.5",
            "osc-scalefullscreen=1.5",
            "osc-deadzonesize=0",
            "osc-title=${media-title}",
        )
    ),
    "volume_max": 100,
    "osd_duration": 3000,  # messages disappear after 3 seconds
    "osd_font_size": 48,
    "osd_border_size": 3,
    "osd_align_x": "center",
    "osd_align_y": "top",
    "osd_playing_msg": "${media-title}",
    "osd_playing_msg_duration": 3000,
}


def _create_mpv(**options: Any) -> Any:
    # Import mpv here so the tests can run without libmpv
    import mpv

    return mpv.MPV(**options)


class MpvPlayer:
    def __init__(
        self,
        mpv_factory: Callable[..., Any] = _create_mpv,
        on_request: Callable[[str], None] | None = None,
        **mpv_options: Any,
    ) -> None:
        options = {
            "keep_open": "yes",  # Keep the last frame so we know when the media ends
            "input_default_bindings": True,
            "input_vo_keyboard": True,
            **_OSD_OPTIONS,
        }
        options.update(mpv_options)
        self._mpv = mpv_factory(**options)
        self._state = PlaybackState()
        self._subscribers: list[Callable[[PlaybackState], None]] = []
        self._lock = threading.Lock()
        self._alive = True  # Becomes False when mpv is closed with q
        self._closed = False
        # Called with "next" or "previous" when the user asks for it in the mpv window
        self._on_request = on_request

        self._mpv.observe_property("time-pos", self._on_position)
        self._mpv.observe_property("duration", self._on_duration)
        self._mpv.observe_property("pause", self._on_pause)
        self._mpv.observe_property("eof-reached", self._on_eof)
        self._mpv.observe_property("volume", self._on_volume)
        self._mpv.event_callback("end-file")(self._on_end_file)
        self._mpv.event_callback("shutdown")(self._on_shutdown)

        register = getattr(self._mpv, "register_message_handler", None)
        if register:
            register("centro", self._on_message)
        command = getattr(self._mpv, "command", None)
        if command:
            for key, action in _KEYS:
                command("keybind", key, action)

    @property
    def state(self) -> PlaybackState:
        return self._state

    def set_title(self, title: str) -> None:
        """Title shown at the top of the screen instead of the file name"""
        self._mpv.force_media_title = title

    def play(self, path: str, start: float = 0.0) -> None:
        self._update(
            status=PlaybackStatus.PLAYING, path=path, position=start, duration=0.0, error=None
        )
        self._mpv.pause = False
        self._mpv.loadfile(path, start=str(start))

    def pause(self) -> None:
        if self._state.status == PlaybackStatus.PLAYING:
            self._mpv.pause = True
            self._update(status=PlaybackStatus.PAUSED)

    def resume(self) -> None:
        if self._state.status == PlaybackStatus.PAUSED:
            self._mpv.pause = False
            self._update(status=PlaybackStatus.PLAYING)

    def seek(self, delta: float) -> None:
        if self._state.status in (PlaybackStatus.PLAYING, PlaybackStatus.PAUSED):
            self._mpv.seek(delta, reference="relative")

    def set_volume(self, volume: int) -> None:
        volume = min(max(volume, 0), 100)
        self._mpv.volume = volume
        self._update(volume=volume)

    def stop(self) -> None:
        if self._alive:
            self._mpv.stop()
        self._update(
            status=PlaybackStatus.STOPPED, path=None, position=0.0, duration=0.0, error=None
        )

    def subscribe(self, callback: Callable[[PlaybackState], None]) -> Callable[[], None]:
        self._subscribers.append(callback)
        return lambda: self._subscribers.remove(callback)

    def close(self) -> None:
        """Free libmpv when the app quits"""
        if not self._closed:
            self._closed = True
            self._alive = False
            self._mpv.terminate()

    def _update(self, **changes: Any) -> None:
        with self._lock:
            self._state = replace(self._state, **changes)
            state = self._state
        for callback in list(self._subscribers):
            callback(state)

    def _is_active(self) -> bool:
        return self._state.status in (PlaybackStatus.PLAYING, PlaybackStatus.PAUSED)

    # The functions below are called by mpv from its own thread

    def _on_position(self, _name: str, value: float | None) -> None:
        if value is not None and self._is_active():
            self._update(position=value)

    def _on_duration(self, _name: str, value: float | None) -> None:
        if value is not None and self._is_active():
            self._update(duration=value)

    def _on_pause(self, _name: str, value: bool | None) -> None:
        # Ignore the pause mpv makes by itself at the end of a file
        if not self._is_active() or value is None:
            return
        status = PlaybackStatus.PAUSED if value else PlaybackStatus.PLAYING
        if status != self._state.status:
            self._update(status=status)

    def _on_volume(self, _name: str, value: float | None) -> None:
        # The volume keys change it inside mpv, so Centro must follow
        if value is not None and round(value) != self._state.volume:
            self._update(volume=round(value))

    def _on_eof(self, _name: str, value: bool | None) -> None:
        if value and self._is_active():
            self._update(status=PlaybackStatus.ENDED, position=self._state.duration)

    def _on_message(self, *args: bytes | str) -> None:
        # python-mpv gives the words of the message as bytes
        words = [a.decode() if isinstance(a, bytes) else a for a in args]
        if words and words[0] in ("next", "previous") and self._on_request is not None:
            self._on_request(words[0])

    def _on_end_file(self, event: Any) -> None:
        data = event.data
        if data is not None and data.reason == _END_FILE_ERROR:
            self._update(
                status=PlaybackStatus.ERROR,
                error=f"Impossible de lire ce fichier (erreur mpv {data.error}).",
            )

    def _on_shutdown(self, _event: Any) -> None:
        # mpv was closed so nothing can be played anymore
        self._alive = False
        self._update(
            status=PlaybackStatus.STOPPED, path=None, position=0.0, duration=0.0, error=None
        )
