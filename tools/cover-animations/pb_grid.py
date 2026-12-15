"""Puls Biznesu cover: 6-screen grid -> homepage flies to centre, tilts in 3D and scrolls section by section -> back.
Usage: python3 pb_grid.py [still T out.png]"""
import cv2, numpy as np, math, subprocess, sys

SRC = "src/pb/"
import os
MOBILE = bool(os.environ.get("MOBILE"))           # portrait 664x720 version
W, H, OW, OH, FPS = (996, 1080, 664, 720, 60) if MOBILE else (1920, 1080, 1280, 720, 60)
DX = -(1920 - W) / 2
BG = (68, 46, 150)  # BGR of #962E44

def ease(x):
    x = min(max(x, 0.0), 1.0)
    return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def dease(x):  # derivative of ease, normalised to peak 1
    if x <= 0 or x >= 1: return 0.0
    d = 12 * x ** 2 if x < .5 else 3 * (-2 * x + 2) ** 2 * 1
    return d / 3.0
def seg(t, a, b): return ease((t - a) / (b - a))
lerp = lambda a, b, k: a + (b - a) * k

# ---------- sources with mip levels ----------
def pyramid(img):
    lv = [(1.0, img)]
    while lv[-1][1].shape[1] > 400:
        s, im = lv[-1]; lv.append((s / 2, cv2.resize(im, (im.shape[1] // 2, im.shape[0] // 2), interpolation=cv2.INTER_AREA)))
    return lv
IMG = {n: pyramid(cv2.imread(SRC + f"{n}.png")) for n in ["1", "2", "3", "4", "5", "6", "scroll"]}

# grid layout measured on Cover.png: (name, x, y, scale)
GRID = [("6", -45.5, 40, 490 / 1024), ("1", 684, 40, 490 / 1024), ("2", 1413, 40, 485 / 1012),
        ("5", -112.5, 560, 481 / 1024), ("4", 604, 560, 481 / 1024), ("3", 1320, 560, 481 / 1024)]
GRID = [(n, x + DX, y, sc) for n, x, y, sc in GRID]
MAIN = 1
MW, MH = 1440, 1024
STOPS = [0, 1925, 3595, 5800, 7965]
HOLD, MOVE = 0.6, 1.0
T_SPREAD = (0.4, 1.9)
T_TILT = (1.5, 2.6)
T_SCROLL0 = 2.8
T_END_SCROLL = T_SCROLL0 + (len(STOPS) - 1) * (HOLD + MOVE) - HOLD      # last move finished
T_UNTILT = (T_END_SCROLL + 0.5, T_END_SCROLL + 1.5)
T_BACK = (T_END_SCROLL + 0.9, T_END_SCROLL + 2.5)
T_RET = (T_END_SCROLL + 0.7, T_END_SCROLL + 2.2)
T = T_BACK[1] + 0.7

FOCUS_W = 820 if MOBILE else 1120
ZOOM = FOCUS_W / (MW * GRID[MAIN][3])
PUSH = 1.55
TILT = dict(rx=8.0, ry=-7.5, rz=1.75)   # 50% lighter; ry/rz flip with every scroll
FOCAL = 2600.0

def scroll_at(t):
    pos, vel = STOPS[0], 0.0
    for i in range(len(STOPS) - 1):
        t0 = T_SCROLL0 + i * (HOLD + MOVE)
        if t >= t0:
            x = (t - t0) / MOVE
            pos = lerp(STOPS[i], STOPS[i + 1], ease(x)); vel = max(vel, dease(x))
    if t >= T_RET[0]:
        k = seg(t, *T_RET); pos = lerp(STOPS[-1], STOPS[0], k)
    return pos, vel

def tilt_side(t):
    s = 1.0
    for i in range(len(STOPS) - 1):
        t0 = T_SCROLL0 + i * (HOLD + MOVE)
        if t >= t0:
            prev = 1.0 if i % 2 == 0 else -1.0
            s = lerp(prev, -prev, ease((t - t0) / MOVE))
    return s

def project(cx, cy, w, h, rx, ry, rz):
    rx, ry, rz = map(math.radians, (rx, ry, rz))
    Rx = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]])
    Ry = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]])
    Rz = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]])
    R = Rz @ Ry @ Rx
    P = []
    for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        X, Y, Z = R @ np.array([x, y, 0.0])
        s = FOCAL / (FOCAL + Z); P.append((cx + X * s, cy + Y * s))
    return np.float32(P)

def draw_quad(can, name, quad, src_rect, alpha=1.0, shadow=0.0):
    """warp source region src_rect=(x,y,w,h) in full-res px onto quad (canvas px)."""
    x0, y0 = np.floor(quad.min(0)).astype(int) - 2; x1, y1 = np.ceil(quad.max(0)).astype(int) + 2
    if shadow > 0:
        sx0, sy0, sx1, sy1 = x0 - 120, y0 - 60, x1 + 120, y1 + 160
        cx0, cy0, cx1, cy1 = max(sx0, 0), max(sy0, 0), min(sx1, W), min(sy1, H)
        if cx1 > cx0 and cy1 > cy0:
            sw, sh = (sx1 - sx0) // 4 + 1, (sy1 - sy0) // 4 + 1
            m = np.zeros((sh, sw), np.uint8)
            q = (quad + [0, 40] - [sx0, sy0]) / 4
            cv2.fillConvexPoly(m, np.int32(q * 16), 255, cv2.LINE_AA, 4)
            m = cv2.GaussianBlur(m, (0, 0), 14).astype(np.float32) / 255
            m = cv2.resize(m, ((sw) * 4, (sh) * 4), interpolation=cv2.INTER_LINEAR)
            m = m[cy0 - sy0:cy1 - sy0, cx0 - sx0:cx1 - sx0]
            can[cy0:cy1, cx0:cx1] *= (1 - shadow * m)[..., None]
    x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, W), min(y1, H)
    if x1 <= x0 or y1 <= y0: return
    w, h = x1 - x0, y1 - y0
    sx, sy, sw, sh = src_rect
    scale = np.linalg.norm(quad[1] - quad[0]) / sw          # canvas px per source px
    lv = IMG[name]
    # pick two mip levels around the needed scale and blend (trilinear)
    idx = 0
    while idx + 1 < len(lv) and lv[idx + 1][0] >= scale: idx += 1
    levels = [(lv[idx], 1.0)]
    if idx + 1 < len(lv) and scale < lv[idx][0]:
        a, b = lv[idx][0], lv[idx + 1][0]
        wgt = (math.log2(a) - math.log2(scale)) / (math.log2(a) - math.log2(b))
        wgt = min(max(wgt, 0), 1) * 0.6
        levels = [(lv[idx], 1 - wgt), (lv[idx + 1], wgt)]
    out = np.zeros((h, w, 3), np.float32)
    for (ls, im), wt in levels:
        if wt <= 0: continue
        src = np.float32([[sx, sy], [sx + sw, sy], [sx + sw, sy + sh], [sx, sy + sh]]) * ls
        Hm = cv2.getPerspectiveTransform(src, np.float32(quad - [x0, y0]))
        out += wt * cv2.warpPerspective(im, Hm, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    m = np.zeros((h, w), np.uint8)
    cv2.fillConvexPoly(m, np.int32(np.round((quad - [x0, y0]) * 16)), 255, cv2.LINE_AA, 4)
    m = (m.astype(np.float32) / 255 * alpha)[..., None]
    roi = can[y0:y1, x0:x1]
    roi[:] = roi * (1 - m) + out * m

def frame(t):
    can = np.empty((H, W, 3), np.float32); can[:] = BG
    k = seg(t, *T_SPREAD) * (1 - seg(t, *T_BACK))         # 0 grid .. 1 focus
    kt = seg(t, *T_TILT) * (1 - seg(t, *T_UNTILT))        # tilt amount
    name, gx, gy, gs = GRID[MAIN]
    mc = np.array([gx + MW * gs / 2, gy + MH * gs / 2])  # main centre on grid
    centre = np.array([W / 2, H / 2])
    z = lerp(1.0, ZOOM, k)
    cam = lambda p: centre * k + mc * (1 - k) + (p - mc) * z   # camera: main panel -> centre, zoom
    # other screens: follow camera + push outwards
    for i, (n, x, y, s) in enumerate(GRID):
        if i == MAIN: continue
        img = IMG[n][0][1]; w, h = img.shape[1] * s, img.shape[0] * s
        c = np.array([x + w / 2, y + h / 2])
        c2 = cam(c) + (c - mc) * z * (PUSH - 1) * k
        q = np.float32([c2 + [-w * z / 2, -h * z / 2], c2 + [w * z / 2, -h * z / 2], c2 + [w * z / 2, h * z / 2], c2 + [-w * z / 2, h * z / 2]])
        draw_quad(can, n, q, (0, 0, img.shape[1], img.shape[0]))
    # main screen
    sc, vel = scroll_at(t)
    c = cam(mc)
    w, h = MW * gs * z, MH * gs * z
    side = tilt_side(t)
    rx = kt * (TILT["rx"] + 2.5 * vel); ry = kt * TILT["ry"] * side; rz = kt * TILT["rz"] * side
    q = project(c[0], c[1] + kt * 10, w, h, rx, ry, rz)
    draw_quad(can, "scroll", q, (0, sc, MW, MH), shadow=0.35 * k)
    return cv2.resize(np.clip(can, 0, 255).astype(np.uint8), (OW, OH), interpolation=cv2.INTER_AREA)

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "still":
        cv2.imwrite(sys.argv[3], frame(float(sys.argv[2]))); sys.exit()
    slug = "puls-biznesu-m" if MOBILE else "puls-biznesu"; n = int(round(T * FPS))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{OW}x{OH}", "-r", str(FPS),
           "-i", "-", "-c:v", "ffv1", "-level", "3", "-pix_fmt", "yuv420p", f"master/{slug}.mkv"]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        f = frame(i / FPS); pr.stdin.write(f.tobytes())
        if i == 0: cv2.imwrite(f"master/{slug}.png", f)
    pr.stdin.close(); pr.wait(); print("frames", n, "T", T)
