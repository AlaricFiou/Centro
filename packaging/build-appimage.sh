#!/usr/bin/env bash
# Builds dist/Centro-<version>-x86_64.AppImage.
# Needs: uv (with `uv sync` done), curl. libmpv is NOT bundled yet: it stays a system
# dependency (libmpv2) until the packaging spike decides how to ship it.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
VERSION="$(uv run python -c 'import centro; print(centro.__version__)')"
APPDIR="$ROOT/build/AppDir"

rm -rf build dist
mkdir -p dist

# 1. Freeze the Python application (interpreter + PySide6 + our code).
uv run pyinstaller --noconfirm --name centro \
  --distpath "$ROOT/build/pyi" --workpath "$ROOT/build/work" --specpath "$ROOT/build" \
  --paths "$ROOT/src" \
  --add-data "$ROOT/src/centro/ui:centro/ui" \
  "$ROOT/packaging/entry.py"

# 2. Assemble the AppDir.
mkdir -p "$APPDIR/usr/lib"
cp -r "$ROOT/build/pyi/centro" "$APPDIR/usr/lib/centro"
cp packaging/centro.desktop packaging/centro.png "$APPDIR/"
cat > "$APPDIR/AppRun" <<'RUN'
#!/bin/sh
HERE="$(dirname "$(readlink -f "$0")")"
exec "$HERE/usr/lib/centro/centro" "$@"
RUN
chmod +x "$APPDIR/AppRun"

# 3. Pack it.
TOOL="$ROOT/build/appimagetool.AppImage"
curl -fsSL -o "$TOOL" \
  https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
chmod +x "$TOOL"
ARCH=x86_64 "$TOOL" --appimage-extract-and-run "$APPDIR" "dist/Centro-${VERSION}-x86_64.AppImage"
echo "Built: dist/Centro-${VERSION}-x86_64.AppImage"
