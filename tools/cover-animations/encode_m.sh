#!/usr/bin/env bash
# mobile (portrait 373:404) cover: master -> 664x720 centre crop (or a native portrait master), H.264 + AV1 + WebP
# usage: ./encode_m.sh <slug> [film]     (film = real footage: native fps, no matrix conversion)
set -e
slug=$1; mode=$2
src=master/$slug-m.mkv; poster=master/$slug-m.png; crop=""
if [ ! -f "$src" ]; then src=master/$slug.mkv; poster=master/$slug.png; crop="crop=664:720:(iw-664)/2:0,"; fi
if [ "$mode" = film ]; then
  VF="${crop}null"; TUNE=film; TAGS=""; R=""
else
  VF="${crop}scale=in_color_matrix=bt601:out_color_matrix=bt709:in_range=tv:out_range=tv"; TUNE=animation
  TAGS="-colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv"; R="-r 60"
fi
ffmpeg -v error -y -i $src -an -vf "$VF" -c:v libx264 -preset veryslow -crf 18 -tune $TUNE -profile:v high -pix_fmt yuv420p $TAGS $R -movflags +faststart out/$slug-m.mp4
ffmpeg -v error -y -i $src -an -vf "$VF" -c:v libsvtav1 -preset 6 -crf 27 -pix_fmt yuv420p $TAGS $R -movflags +faststart out/$slug-m-av1.mp4 2>/dev/null
if [ -n "$crop" ]; then ffmpeg -v error -y -i $poster -vf "crop=664:720:(iw-664)/2:0" -quality 90 out/$slug-m.webp
else ffmpeg -v error -y -i $poster -quality 90 out/$slug-m.webp; fi
echo "mobile $slug $(du -k out/$slug-m.mp4 | cut -f1)K $(du -k out/$slug-m-av1.mp4 | cut -f1)K $(du -k out/$slug-m.webp | cut -f1)K"
