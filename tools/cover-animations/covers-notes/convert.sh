#!/usr/bin/env bash
# Użycie: ./covers/convert.sh export-z-figmy.mp4 bankier-notowania
# Tworzy: <nazwa>.mp4 (H.264), <nazwa>-av1.mp4 (AV1), <nazwa>.webp (poster)
set -euo pipefail
in="$1"; name="$2"; dir="$(cd "$(dirname "$0")" && pwd)"
ffmpeg -y -i "$in" -an -vf "scale=1280:720:flags=lanczos" -c:v libx264 -preset veryslow -crf 17 -tune animation -profile:v high -pix_fmt yuv420p -movflags +faststart "$dir/$name.mp4"
ffmpeg -y -i "$in" -an -vf "scale=1280:720:flags=lanczos" -c:v libsvtav1 -preset 5 -crf 26 -svtav1-params tune=0 -pix_fmt yuv420p -movflags +faststart "$dir/$name-av1.mp4"
ffmpeg -y -i "$in" -frames:v 1 -vf "scale=1280:720:flags=lanczos" -quality 90 "$dir/$name.webp"
ls -lh "$dir/$name"*
