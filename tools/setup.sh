#!/usr/bin/env bash
# Gets a machine ready. Safe to run again. Cloud sessions run it on their own (.claude/settings.json).
set -u
if ! command -v ffmpeg >/dev/null; then
  if [ "$(uname)" = Darwin ]; then
    echo "ffmpeg is missing. Install it with: brew install ffmpeg"
  else
    SUDO=""; [ "$(id -u)" -eq 0 ] || SUDO=sudo
    ($SUDO apt-get update -qq && $SUDO apt-get install -y -qq ffmpeg) >/tmp/setup-ffmpeg.log 2>&1 \
      || echo "ffmpeg did not install. See /tmp/setup-ffmpeg.log"
  fi
fi
python3 "$(dirname "$0")/studio.py" fetch || echo "Could not fetch GSAP or the sounds. Try: python3 tools/studio.py fetch"
python3 "$(dirname "$0")/studio.py" doctor || true
