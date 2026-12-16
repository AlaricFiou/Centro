# Packaging

Builds the Linux package (AppImage) of Centro.

## Build

```sh
uv sync
./packaging/build-appimage.sh   # -> dist/Centro-<version>-x86_64.AppImage
```

Needs `uv` and `curl`. PyInstaller freezes Python, PySide6 and the application;
`appimagetool` packs the result.

## Test on a clean system

```sh
./packaging/test-appimage.sh
```

Starts the AppImage in an `ubuntu:24.04` container with only the libraries listed
below, then runs `--version` and `--smoke-test` (the UI starts, then exits) in
offscreen mode. Needs Docker. CI runs the same script.

## System libraries

The graphics stack is **not bundled**: it must come from the host.

| Library | Ubuntu 24.04 package |
| --- | --- |
| `libGL.so.1` | `libgl1` |
| `libEGL.so.1` | `libegl1` |
| `libdrm.so.2` | `libdrm2` |
| `libwayland-client/cursor/egl/server` | `libwayland-client0`, `libwayland-cursor0`, `libwayland-egl1`, `libwayland-server0` |
| `libxcb.so.1` | `libxcb1` |
| `libxcb-dri3.so.0` | `libxcb-dri3-0` |

A desktop Ubuntu already has them; minimal systems (containers, CI) do not.

Other requirements:

- `libfuse2t64` to run an AppImage directly. Without it, run with
  `APPIMAGE_EXTRACT_AND_RUN=1`.
- `libmpv2` once playback is integrated (system dependency, see ADR 0008).

## Known limits

- Built on `ubuntu-24.04`, the oldest supported target (glibc compatibility).
- The offscreen smoke test checks loading, not rendering on a real display.
- `libmpv` is not bundled.
