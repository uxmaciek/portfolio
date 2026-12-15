"""InfoShare Academy cover: stock footage background (10 s, centre crop to 16:9, native fps) + logo tile from Cover.svg.
Usage:  python3 isa_cover.py                -> poster only (B&W photo from Cover.svg)
        python3 isa_cover.py clip.mp4 [start_s] -> 10 s video + poster (first frame)"""
import sys, subprocess, numpy as np
from PIL import Image, ImageDraw
SRC = "src/isa/"; OW, OH, S = 1280, 720, 1280 / 1920
# logo tile: 500x500 at (710,290), rx 24 (design px)
tile = Image.open(SRC + "img1.png").convert("RGBA").resize((round(500 * S * 4),) * 2, Image.LANCZOS)
m = Image.new("L", tile.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, tile.size[0] - 1, tile.size[1] - 1], radius=24 * S * 4, fill=255)
tile.putalpha(m); tile = tile.resize((round(500 * S),) * 2, Image.LANCZOS); tile.save(SRC + "logo_tile.png")
LX, LY = round(710 * S), round(290 * S)
if len(sys.argv) == 1:
    bg = Image.open(SRC + "img0.png").convert("RGB").resize((1920, 1280), Image.LANCZOS).crop((0, 100, 1920, 1180))
    bg = bg.resize((OW, OH), Image.LANCZOS).convert("L").convert("RGB")
    bg.paste(tile, (LX, LY), tile); bg.save("out/infoshare-academy.png")
    bg.save("out/infoshare-academy.webp", quality=90)
    print("poster only")
else:
    clip, start = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "0"
    fc = (f"[0:v]scale={OW}:{OH}:force_original_aspect_ratio=increase,crop={OW}:{OH}[bg];"
          f"[bg][1:v]overlay={LX}:{LY}:format=auto,format=yuv420p[v]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", start, "-t", "10", "-i", clip, "-i", SRC + "logo_tile.png",
                    "-filter_complex", fc, "-map", "[v]", "-an", "-c:v", "ffv1", "-level", "3", "master/infoshare-academy.mkv"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "master/infoshare-academy.mkv", "-frames:v", "1", "master/infoshare-academy.png"], check=True)
    subprocess.run(["./encode.sh", "infoshare-academy"], check=True)
# NOTE: real footage -> encoded at native fps with tune=film (not encode.sh):
# ffmpeg -i master/infoshare-academy.mkv -an -c:v libx264 -preset veryslow -crf 19 -tune film -movflags +faststart out/infoshare-academy.mp4
# ffmpeg -i master/infoshare-academy.mkv -an -c:v libsvtav1 -preset 6 -crf 30 -movflags +faststart out/infoshare-academy-av1.mp4
