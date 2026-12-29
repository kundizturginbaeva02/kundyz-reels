#!/bin/bash
# Kundyz Reels ортасын дайындау
cd "$(dirname "$0")" || exit 1
LIBS="$(ldconfig -p)"
if ! command -v ffmpeg >/dev/null || [[ "$LIBS" != *libEGL.so.1* || "$LIBS" != *libGLESv2.so.2* ]]; then
  apt-get update -qq && apt-get install -y -qq ffmpeg libegl1 libgles2 >/dev/null
fi
PKGS="pillow numpy opencv-python-headless faster-whisper piper-tts<2 mediapipe"
python3 -m pip install -q --break-system-packages $PKGS || python3 -m pip install -q $PKGS
python3 reels.py tekseru || true
