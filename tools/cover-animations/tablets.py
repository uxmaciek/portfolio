"""PB Konferencje cover: two tablets from a photo mockup, floating, with pages scrolling section by section.
Usage: python3 tablets.py [still T out.png] | (renders master/pb-konferencje.mkv + .png poster)"""
import cv2, numpy as np, json, subprocess, sys, math

SRC = "src/pbk/"
W, H = 1920, 1080          # render size (downsampled to 1280x720)
OW, OH = 1280, 720
FPS = 60
BG = 246
SW, SH, MG = 1600, 1000, 140          # canonical screen rect, margin
CW, CH = SW + 2 * MG, SH + 2 * MG
PS = 2 / 3                             # page prescale (1440 -> 960)
K = SW / 1440                          # canonical px per page px

# ---------- timeline ----------
T = 15.2
A_MOVE, R_ROT = 30.0, 1.4              # mock px amplitude, degrees
def ease(x):
    x = min(max(x, 0), 1)
    return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def scroll_at(t, stops, starts, ret):
    s = stops[0]; pos = stops[0]
    for i, t0 in enumerate(starts):
        if t >= t0: pos = stops[i] + (stops[i + 1] - stops[i]) * ease((t - t0) / 0.9)
    r0, rd = ret
    if t >= r0: pos = stops[-1] + (stops[0] - stops[-1]) * ease((t - r0) / rd)
    return pos

PAGES = {
    "top": dict(img="master.png", hh=120, stops=[0, 680, 1240, 2200, 3650, 4520, 5701],
                starts=[1.0 + 2 * i for i in range(6)], ret=(13.2, 1.4), quad="q1", sign=+1),
    "bot": dict(img="details.png", hh=122, stops=[0, 470, 870, 1390, 1880, 2240, 2628],
                starts=[2.0 + 2 * i for i in range(6)], ret=(13.7, 1.4), quad="q2", sign=-1),
}

# ---------- geometry ----------
Q = json.load(open(SRC + "quads.json"))
canon = np.float32([[MG, MG], [MG + SW, MG], [MG + SW, MG + SH], [MG, MG + SH]])
HK = {k: cv2.getPerspectiveTransform(canon, np.float32(Q[k])).astype(np.float64) for k in ("q1", "q2")}
CENTER = {k: np.mean(Q[k], 0) for k in ("q1", "q2")}
SCALE = 0.9
G = np.array([[SCALE, 0, W / 2 - 832 * SCALE], [0, SCALE, H / 2 - 637 * SCALE], [0, 0, 1]])

def rr_mask(L, Tt, R, B, rad, shape=(CH, CW), ss=4):
    m = np.zeros((shape[0] * ss, shape[1] * ss), np.uint8)
    cv2.rectangle(m, ((L + rad) * ss, Tt * ss), ((R - rad) * ss, B * ss), 255, -1)
    cv2.rectangle(m, (L * ss, (Tt + rad) * ss), (R * ss, (B - rad) * ss), 255, -1)
    for cx, cy in ((L + rad, Tt + rad), (R - rad, Tt + rad), (R - rad, B - rad), (L + rad, B - rad)):
        cv2.circle(m, (cx * ss, cy * ss), rad * ss, 255, -1)
    return cv2.resize(m, (shape[1], shape[0]), interpolation=cv2.INTER_AREA).astype(np.float32) / 255

def screen_hole(ss=4, grow=1.5):
    m = np.zeros((CH * ss, CW * ss), np.uint8)
    L, Tt, R, B, rad = MG - grow, MG - grow, MG + SW + grow, MG + SH + grow, 10
    P = lambda pts: np.int32(np.round(np.array(pts) * ss))
    cv2.rectangle(m, tuple(P([L + rad, Tt])), tuple(P([R - rad, B])), 255, -1)
    cv2.rectangle(m, tuple(P([L, Tt + rad])), tuple(P([R, B - rad])), 255, -1)
    for cx, cy in ((L + rad, Tt + rad), (R - rad, Tt + rad), (R - rad, B - rad), (L + rad, B - rad)):
        cv2.circle(m, tuple(P([cx, cy])), rad * ss, 255, -1)
    # camera notch (measured on the mockup, both tablets)
    cv2.fillPoly(m, [P([[884, 120], [994, 120], [976, 153.5], [904, 153.5]])], 0, cv2.LINE_AA)
    m = cv2.GaussianBlur(m, (0, 0), 1.2 * ss)
    return cv2.resize(m, (CW, CH), interpolation=cv2.INTER_AREA).astype(np.float32) / 255

def build_sprites():
    im = cv2.imread(SRC + "mock.webp").astype(np.float32)
    hsv = cv2.cvtColor(im.astype(np.uint8), cv2.COLOR_BGR2HSV)
    scr = ((hsv[..., 1] > 60) & (hsv[..., 2] > 40)).astype(np.uint8) * 255
    scr = cv2.morphologyEx(scr, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    diff = np.abs(im - BG).max(2)
    alpha = np.clip((diff - 6) / 40, 0, 1)
    un = lambda img, k, f=cv2.INTER_CUBIC: cv2.warpPerspective(img, HK[k], (CW, CH), flags=f | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    ext = {"q1": (109, 110, 1768, 1180), "q2": (107, 110, 1777, 1174)}
    S = {}
    for k in ("q1", "q2"):
        tex = un(im, k); a = np.clip(un(alpha, k, cv2.INTER_LINEAR), 0, 1)
        hole = screen_hole()
        rr = rr_mask(*ext[k], 58)
        S[k] = dict(tex=tex, a=a, hole=hole, rr=rr)
    # bottom tablet: its top-left corner is hidden under the top tablet -> borrow from the top tablet
    a1img = cv2.warpPerspective(S["q1"]["rr"], HK["q1"], (im.shape[1], im.shape[0]))
    occ = np.clip(cv2.warpPerspective(a1img, HK["q2"], (CW, CH), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP), 0, 1)
    occ = cv2.GaussianBlur(cv2.dilate(occ, np.ones((9, 9), np.uint8)), (0, 0), 2)
    for key in ("tex", "a", "hole"):
        s2, s1 = S["q2"][key], S["q1"][key]
        o = occ[..., None] if s2.ndim == 3 else occ
        S["q2"][key] = s2 * (1 - o) + s1 * o
    out = {}
    for k, s in S.items():
        a = np.minimum(s["a"], s["rr"]); a = np.maximum(a, s["rr"] * (s["hole"] > 0.02))  # fill full device
        col = (s["tex"] - (1 - a[..., None]) * BG) / np.maximum(a[..., None], 1e-3)
        col = np.clip(col, 0, 255)
        bez = np.array([12, 11, 11], np.float32)
        col = col * (1 - s["hole"][..., None]) + bez * s["hole"][..., None]   # screen -> bezel colour under the content
        sa = a * (1 - s["hole"])
        pre = np.dstack([col * sa[..., None], sa])                           # premultiplied BGRA float
        small = cv2.resize(s["rr"], (CW // 4, CH // 4), interpolation=cv2.INTER_AREA)
        shadow = cv2.resize(cv2.GaussianBlur(small, (0, 0), 9), (CW, CH), interpolation=cv2.INTER_LINEAR)
        out[k] = dict(pre=pre.astype(np.float32), shadow=shadow.astype(np.float32))
    return out

SPR = build_sprites()
for p in PAGES.values():
    img = cv2.imread(SRC + p["img"])
    p["page"] = cv2.resize(img, (int(1440 * PS), int(img.shape[0] * PS)), interpolation=cv2.INTER_AREA)
    p["head"] = p["page"][: int(p["hh"] * PS)]; p["hh"] = int(p["hh"] * PS) / PS

def place(k, t, sign):
    ph = 2 * math.pi * t / T
    dy = sign * A_MOVE * math.sin(ph); th = math.radians(sign * R_ROT * math.sin(ph))
    cx, cy = CENTER[k]
    c, s = math.cos(th), math.sin(th)
    Mo = np.array([[c, -s, cx - c * cx + s * cy], [s, c, cy + dy - s * cx - c * cy], [0, 0, 1]])
    return G @ Mo @ HK[k]

def proj(Hm, pts):
    p = cv2.perspectiveTransform(np.float32(pts).reshape(-1, 1, 2), Hm).reshape(-1, 2); return p

def poly_mask(pts, ox, oy, w, h):
    m = np.zeros((h, w), np.uint8)
    cv2.fillConvexPoly(m, np.int32(np.round((pts - [ox, oy]) * 16)), 255, cv2.LINE_AA, 4)
    return m.astype(np.float32) / 255

def frame(t):
    can = np.full((H, W, 3), BG, np.float32)
    for name in ("bot", "top"):
        p = PAGES[name]; k = p["quad"]
        Pk = place(k, t, p["sign"])
        corners = proj(Pk, [[0, 0], [CW, 0], [CW, CH], [0, CH]])
        x0, y0 = np.floor(corners.min(0) - 60).astype(int); x1, y1 = np.ceil(corners.max(0) + 90).astype(int)
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, W), min(y1, H); w, h = x1 - x0, y1 - y0
        Tr = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]], float)
        roi = can[y0:y1, x0:x1]
        # shadow (offset down)
        Ts = np.array([[1, 0, 0], [0, 1, 22], [0, 0, 1]], float)
        sh = cv2.warpPerspective(SPR[k]["shadow"], Tr @ Ts @ Pk, (w, h), flags=cv2.INTER_LINEAR)
        roi *= (1 - 0.16 * sh)[..., None]
        # page content
        tl = (t - (0 if name == "top" else 0)) % T
        sc = scroll_at(tl, p["stops"], p["starts"], p["ret"])
        Cm = np.array([[K / PS, 0, MG], [0, K / PS, MG - sc * K], [0, 0, 1]])
        content = cv2.warpPerspective(p["page"], Tr @ Pk @ Cm, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        e = 6
        scr_pts = proj(Pk, [[MG - e, MG - e], [MG + SW + e, MG - e], [MG + SW + e, MG + SH + e], [MG - e, MG + SH + e]])
        m = poly_mask(scr_pts, x0, y0, w, h)[..., None]
        roi[:] = roi * (1 - m) + content * m
        # sticky header
        Ch = np.array([[K / PS, 0, MG], [0, K / PS, MG], [0, 0, 1]])
        head = cv2.warpPerspective(p["head"], Tr @ Pk @ Ch, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        hb = MG + p["hh"] * K
        hm = poly_mask(proj(Pk, [[MG - e, MG - e], [MG + SW + e, MG - e], [MG + SW + e, hb], [MG - e, hb]]), x0, y0, w, h)[..., None]
        roi[:] = roi * (1 - hm) + head * hm
        # device on top
        dv = cv2.warpPerspective(SPR[k]["pre"], Tr @ Pk, (w, h), flags=cv2.INTER_LINEAR)
        roi[:] = roi * (1 - dv[..., 3:4]) + dv[..., :3]
    out = cv2.resize(np.clip(can, 0, 255).astype(np.uint8), (OW, OH), interpolation=cv2.INTER_AREA)
    return out

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "still":
        cv2.imwrite(sys.argv[3], frame(float(sys.argv[2]))); sys.exit()
    slug = "pb-konferencje"; n = int(round(T * FPS))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{OW}x{OH}", "-r", str(FPS),
           "-i", "-", "-c:v", "ffv1", "-level", "3", "-pix_fmt", "yuv420p", f"master/{slug}.mkv"]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        f = frame(i / FPS); pr.stdin.write(f.tobytes())
        if i == 0: cv2.imwrite(f"master/{slug}.png", f)
    pr.stdin.close(); pr.wait(); print("frames", n)
