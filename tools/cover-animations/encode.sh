#!/usr/bin/env bash
# encode one master: H.264 (CRF17, veryslow) + AV1 (CRF26) + WebP poster
# Masters are yuv420p converted from RGB with the BT.601 matrix (ffmpeg default for rgb->yuv).
# Browsers decode untagged HD video as BT.709, which shifts saturated colours (e.g. lime #DBFE01 -> #DBEA00),
# so convert to BT.709 and tag the streams explicitly: the video then matches the poster exactly.
set -e
slug=$1
CS="scale=in_color_matrix=bt601:out_color_matrix=bt709:in_range=tv:out_range=tv"
TAGS="-colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv"
ffmpeg -v error -y -i master/$slug.mkv -an -vf "$CS" -c:v libx264 -preset veryslow -crf 17 -tune animation -profile:v high -pix_fmt yuv420p $TAGS -r 60 -movflags +faststart out/$slug.mp4
ffmpeg -v error -y -i master/$slug.mkv -an -vf "$CS" -c:v libsvtav1 -preset 6 -crf 26 -svtav1-params tune=0 -pix_fmt yuv420p $TAGS -r 60 -movflags +faststart out/$slug-av1.mp4 2>/dev/null
ffmpeg -v error -y -i master/$slug.png -quality 90 out/$slug.webp
echo "encoded $slug $(du -k out/$slug.mp4 | cut -f1)K $(du -k out/$slug-av1.mp4 | cut -f1)K $(du -k out/$slug.webp | cut -f1)K"
