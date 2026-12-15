"""Techni Schools cover: stock footage (10 s, native fps) + vector maze logo tile (redrawn from the pixelated PNG).
Usage: python3 ts_cover.py clip.mp4 [start_s]"""
import sys, json, subprocess
from PIL import Image, ImageDraw
SRC = "src/ts/"; OW, OH, S = 1280, 720, 1280 / 1920
BLUE = (60, 0, 196)                                # #3C00C4
m = json.load(open(SRC + "maze.json")); X, Y, cells = m["X"], m["Y"], m["cells"]
K = 8                                              # supersampling
size = round(500 * S)                              # 333 px tile in the 1280 frame
big = Image.new("RGBA", (size * K,) * 2, (0, 0, 0, 0)); d = ImageDraw.Draw(big)
f = size * K / 500
d.rounded_rectangle([0, 0, size * K - 1, size * K - 1], radius=24 * f, fill=BLUE + (255,))
for j, row in enumerate(cells):
    for i, v in enumerate(row):
        if v: d.rectangle([X[i] * f, Y[j] * f, X[i + 1] * f - 1, Y[j + 1] * f - 1], fill=(255, 255, 255, 255))
tile = big.resize((size, size), Image.LANCZOS); tile.save(SRC + "logo_tile.png")
big.resize((1000, 1000), Image.LANCZOS).save(SRC + "logo_vector_1000.png")
LX, LY = round(710 * S), round(290 * S)
clip, start = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "0"
fc = f"[0:v]scale={OW}:{OH}:force_original_aspect_ratio=increase,crop={OW}:{OH}[bg];[bg][1:v]overlay={LX}:{LY}:format=auto,format=yuv420p[v]"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", start, "-t", "10", "-i", clip, "-i", SRC + "logo_tile.png",
                "-filter_complex", fc, "-map", "[v]", "-an", "-c:v", "ffv1", "-level", "3", "master/techni-schools.mkv"], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "master/techni-schools.mkv", "-frames:v", "1", "master/techni-schools.png"], check=True)
s = "techni-schools"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"master/{s}.mkv", "-an", "-c:v", "libx264", "-preset", "veryslow", "-crf", "19",
                "-tune", "film", "-profile:v", "high", "-pix_fmt", "yuv420p", "-movflags", "+faststart", f"out/{s}.mp4"], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"master/{s}.mkv", "-an", "-c:v", "libsvtav1", "-preset", "6", "-crf", "30",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", f"out/{s}-av1.mp4"], check=True, stderr=subprocess.DEVNULL)
Image.open(f"master/{s}.png").save(f"out/{s}.webp", quality=90)
