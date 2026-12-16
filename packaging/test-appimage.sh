#!/usr/bin/env bash
# Starts dist/Centro-*.AppImage on a clean Ubuntu 24.04 (Docker) that only has the
# system libraries documented in packaging/README.md.

export LANG=C.UTF-8 APPIMAGE_EXTRACT_AND_RUN=1 QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software

set -euo pipefail
cd "$(dirname "$0")/.."

ls dist/Centro-*-x86_64.AppImage >/dev/null  # fails early if nothing was built

docker run --rm -v "$PWD/dist:/dist:ro" ubuntu:24.04 bash -euc '
  apt-get update -qq
  apt-get install -y -qq --no-install-recommends \
    libgl1 libegl1 libdrm2 \
    libwayland-client0 libwayland-cursor0 libwayland-egl1 libwayland-server0 \
    libxcb1 libxcb-dri3-0 >/dev/null
  cp /dist/Centro-*-x86_64.AppImage /tmp/centro
  chmod +x /tmp/centro
  export APPIMAGE_EXTRACT_AND_RUN=1 QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software
  /tmp/centro --version
  /tmp/centro --smoke-test
'
echo "AppImage starts on a clean ubuntu:24.04"
