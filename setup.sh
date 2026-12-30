#!/bin/bash
# Kundyz Reels ортасын дайындау
cd "$(dirname "$0")" || exit 1
LIBS="$(ldconfig -p)"
if ! command -v ffmpeg >/dev/null || [[ "$LIBS" != *libEGL.so.1* || "$LIBS" != *libGLESv2.so.2* ]]; then
  apt-get update -qq && apt-get install -y -qq ffmpeg libegl1 libgles2 >/dev/null
fi
PKGS="pillow numpy opencv-python-headless faster-whisper piper-tts<2 mediapipe playwright"
python3 -m pip install -q --break-system-packages $PKGS || python3 -m pip install -q $PKGS
# 3D сахналарға арналған жасырын браузер
python3 -m playwright install --with-deps chromium >/dev/null 2>&1 || python3 -m playwright install chromium >/dev/null || \
  echo "Ескерту: 3D браузері орнатылмады, 3D стиль жұмыс істемеуі мүмкін"
# «Мысық Мырза» мультигіне (matin-video скилі) керек
if command -v npm >/dev/null; then
  { npm i -g playwright && npx --yes playwright install chromium; } >/dev/null 2>&1 || \
    echo "Ескерту: Мысық Мырза стилі жұмыс істемеуі мүмкін"
fi
# Қосымша үш скилдің модельдері мен дауысы
python3 .claude/skills/montazh-kz/scripts/montazh.py setup || true
python3 .claude/skills/montazh-pro/scripts/pro.py setup || true
python3 -c "import sys; sys.path.insert(0, '.claude/skills/matin-video/scripts'); import matin; matin.piper_paths()" || true
python3 reels.py tekseru || true
