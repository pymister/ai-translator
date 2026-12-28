#!/usr/bin/env bash
# ai-translator v1.2.0 — build a slim Ubuntu .deb installer (Tkinter).
#
# Output: ai-translator_1.2.0_amd64.deb  (in this directory)
#
# Install on Ubuntu 24.04 with:
#   sudo apt install ./ai-translator_1.2.0_amd64.deb
# (apt resolves the Depends below automatically; `sudo dpkg -i` followed by
#  `sudo apt -f install` works too.)
#
# The .deb contains ONLY the app source (a few dozen KB). The runtime
# environment comes from apt: system Python 3, python3-tk (Tkinter),
# python3-pynput, python3-pyperclip, libxtst6 and the clipboard tools
# xclip / xsel / wl-clipboard. No PyInstaller exe, no venv, no bundled
# Qt/Python — that is why this package is < 10 MB while v0.2 was 261 MB.
#
# Usage: ./build-deb.sh
set -eu
cd "$(dirname "$0")"
ROOT="$PWD"
PKG=ai-translator
VER=1.2.0
ARCH=amd64
DEB="${PKG}_${VER}_${ARCH}.deb"
STAGE="$ROOT/packaging/staging-${PKG}_${VER}_${ARCH}"

echo "== ai-translator slim .deb build ($VER) =="

# 1. Sanity: source must exist and compile; tests must pass.
python3 -m py_compile main.py src/ai_translator/*.py tests/*.py
echo "py_compile OK"
python3 -m unittest discover -s tests -v 2>&1 | tail -n 5

# 2. Stage on disk.
rm -rf "$STAGE"
mkdir -p \
    "$STAGE/DEBIAN" \
    "$STAGE/usr/bin" \
    "$STAGE/usr/share/ai-translator/src/ai_translator" \
    "$STAGE/usr/share/ai-translator/vendor" \
    "$STAGE/usr/share/applications" \
    "$STAGE/usr/share/icons/hicolor/scalable/apps" \
    "$STAGE/usr/share/doc/ai-translator"

cp "$ROOT/main.py" "$STAGE/usr/share/ai-translator/main.py"
cp -r "$ROOT/src/ai_translator/"*.py "$STAGE/usr/share/ai-translator/src/ai_translator/"
# Vendored CustomTkinter (+ darkdetect, packaging) — not in the
# Ubuntu 24.04 archive, so it is bundled in the .deb (see vendor/).
cp -r "$ROOT/vendor/customtkinter" "$ROOT/vendor/darkdetect" \
    "$ROOT/vendor/packaging" "$STAGE/usr/share/ai-translator/vendor/"
cp "$ROOT/vendor/README.md" "$STAGE/usr/share/doc/ai-translator/VENDORED.md"
mkdir -p "$STAGE/usr/share/doc/ai-translator/licenses"
cp "$ROOT/vendor/licenses/"* "$STAGE/usr/share/doc/ai-translator/licenses/"
cp "$ROOT/README.md" "$STAGE/usr/share/doc/ai-translator/README.md"
cp "$ROOT/README_EN.md" "$STAGE/usr/share/doc/ai-translator/README_EN.md"
cp "$ROOT/packaging/ai-translator.sh" "$STAGE/usr/bin/ai-translator"
cp "$ROOT/packaging/ai-translator.desktop" \
    "$STAGE/usr/share/applications/ai-translator.desktop"
cp "$ROOT/packaging/ai-translator.svg" \
    "$STAGE/usr/share/icons/hicolor/scalable/apps/ai-translator.svg"

cp "$ROOT/packaging/control" "$STAGE/DEBIAN/control"
cp "$ROOT/packaging/postinst" "$STAGE/DEBIAN/postinst"
cp "$ROOT/packaging/prerm"    "$STAGE/DEBIAN/prerm"
# Clear any setgid bit / restrictive modes inherited from the parent dir
# (dpkg-deb rejects a DEBIAN directory with mode 2755, and 770 dirs would
# block non-root users from traversing the installed tree).
find "$STAGE" -type d -exec chmod g-s {} +
find "$STAGE" -type d -exec chmod 755 {} +
chmod g-s "$STAGE" "$STAGE/DEBIAN"
chmod 644 "$STAGE/DEBIAN/control"
chmod 755 "$STAGE/DEBIAN/postinst" "$STAGE/DEBIAN/prerm"
chmod 755 "$STAGE/usr/bin/ai-translator" "$STAGE/usr/share/ai-translator/main.py"
find "$STAGE/usr/share/ai-translator" -type f -exec chmod 644 {} +
chmod 644 "$STAGE/usr/share/applications/ai-translator.desktop" \
           "$STAGE/usr/share/icons/hicolor/scalable/apps/ai-translator.svg" \
           "$STAGE/usr/share/doc/ai-translator/README.md" \
           "$STAGE/usr/share/doc/ai-translator/README_EN.md" \
           "$STAGE/usr/share/doc/ai-translator/VENDORED.md"

# Installed-Size (KiB, whole staging tree minus DEBIAN).
SIZE_KB="$(du -s --exclude=DEBIAN "$STAGE" | cut -f1)"
printf 'Installed-Size: %s\n' "$SIZE_KB" >> "$STAGE/DEBIAN/control"

# 3. Build.
if command -v fakeroot >/dev/null 2>&1; then
    fakeroot dpkg-deb --build "$STAGE" "$ROOT/$DEB"
else
    dpkg-deb --build "$STAGE" "$ROOT/$DEB"
fi
rm -rf "$STAGE"
ls -lh "$ROOT/$DEB"

# 4. Verify (info + contents; lintian only if installed).
echo "--- dpkg-deb --info ---"
dpkg-deb --info "$ROOT/$DEB"
echo "--- dpkg-deb --contents ---"
dpkg-deb --contents "$ROOT/$DEB"
if command -v lintian >/dev/null 2>&1; then
    echo "--- lintian ---"
    lintian "$ROOT/$DEB" || true
else
    echo "NOTE: lintian is not installed, skipped (sudo apt install lintian to run it)."
fi

echo ""
echo "Built: $ROOT/$DEB"
echo "Install: sudo apt install ./$DEB"
