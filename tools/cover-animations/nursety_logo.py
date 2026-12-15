"""NurseTy cover: the brand logo animation (dots -> rings -> logo + glitch wordmark) on a light background.
Starts/ends on Cover.svg (emblem over a construction grid); the grid hides during the animation.
Usage: python3 nursety_logo.py [still T out.png]"""
import cairo, math, re, subprocess, sys, random
import numpy as np

SRC = "src/nt2/"
W, H, OW, OH, FPS = 1920, 1080, 1280, 720, 60
OS = OW / W
BG = (0xF2 / 255,) * 3
INK = (0x23 / 255, 0x0D / 255, 0x32 / 255)          # wordmark: the brand's dark purple

# ---------- svg ----------
SVG = open(SRC + "cover.svg").read()
GRID = re.findall(r'<path d="([^"]+)" stroke-miterlimit="10" stroke="black"/>', SVG)
FILLS = re.findall(r'<path d="([^"]+)" fill="(#[0-9A-F]{6})"/>', SVG)
def hexc(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
RINGS = [(d, hexc(c)) for d, c in FILLS if "C" in d and not d.startswith(("M875", "M1042"))]
DOTS = [(875.912, 456.759), (1042.87, 624.036)]; DOT_R = 16.763; PINK = hexc("#DB3F78")
# ring pairs from the inside (pink) to the outside (dark)
PAIRS = [RINGS[i:i + 2] for i in range(0, 8, 2)] + [RINGS[8:10]]
def tok(d): return re.findall(r"[MLHVCZ]|-?\d*\.?\d+(?:e-?\d+)?", d)
def path(cr, d):
    t = tok(d); i = 0; x = y = 0; cmd = None
    while i < len(t):
        if t[i] in "MLHVCZ": cmd = t[i]; i += 1
        if cmd == "Z": cr.close_path(); continue
        if cmd == "M": x, y = float(t[i]), float(t[i + 1]); i += 2; cr.move_to(x, y); cmd = "L"
        elif cmd == "L": x, y = float(t[i]), float(t[i + 1]); i += 2; cr.line_to(x, y)
        elif cmd == "H": x = float(t[i]); i += 1; cr.line_to(x, y)
        elif cmd == "V": y = float(t[i]); i += 1; cr.line_to(x, y)
        elif cmd == "C":
            a = list(map(float, t[i:i + 6])); i += 6; cr.curve_to(*a); x, y = a[4], a[5]

# ---------- wordmark (alpha mask taken from the reference animation, 1:1 with the 1920 frame) ----------
import cv2
A = cv2.imread(SRC + "wm_alpha.png", cv2.IMREAD_GRAYSCALE)
WM_X, WM_Y = 760, 450
bgra = np.zeros((A.shape[0], A.shape[1], 4), np.uint8)
af = A.astype(np.float32) / 255
for i, c in enumerate((INK[2], INK[1], INK[0])): bgra[..., i] = (c * 255 * af).astype(np.uint8)
bgra[..., 3] = A
WM = cairo.ImageSurface.create_for_data(bytearray(bgra.tobytes()), cairo.FORMAT_ARGB32, A.shape[1], A.shape[0], A.shape[1] * 4)
LETTERS = [(793, 875), (908, 989), (1021, 1096), (1109, 1185), (1209, 1275), (1291, 1336), (1346, 1421)]

# ---------- easing ----------
def clamp(x): return min(max(x, 0.0), 1.0)
def io(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def out(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x, s=1.6): x = clamp(x); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2
def seg(t, a, b, e=io): return e((t - a) / (b - a))
lerp = lambda a, b, k: a + (b - a) * k

# ---------- layout ----------
C0 = (959.0, 540.0)                    # emblem centre on the cover
C1 = (622.0, 539.5); S1 = 248 / 444    # emblem in the final lock-up (reference video)
DOT_OFF = (DOTS[1][0] - C0[0], DOTS[1][1] - C0[1])     # (+84, +84): diagonal
DOT_DIST = math.hypot(*DOT_OFF)

# ---------- timeline ----------
SLOW = 1.65                            # 1-3 s segment slowed down (10 s loop)
GRID_OUT = (0.45, 0.85); COLLAPSE = (0.5, 1.247)
DOTS_FLAT = (0.75, 1.33)                # dots swing from the diagonal to a horizontal pair
PULSE = (1.33, 2.402)
DOTS_BACK = (2.402, 2.815)                # swing back to the diagonal
GROW = (2.65, 3.887)                     # rings grow (with an echo) a bit past cover size
SETTLE = (3.887, 4.5)
TO_LEFT = (4.55, 5.0)
WM_IN = 5.0                            # letters, 0.08 s apart, 0.22 s glitch each
WM_OUT = (8.3, 8.65)
HOME = (8.55, 9.35); GRID_IN = (9.1, 9.6)
T = 10.0

def ring_state(t):
    """per ring pair (inner..outer): (scale, alpha, rot)"""
    st = []
    for i in range(5):
        d_out = (4 - i) * 0.05                                          # collapse: inner first
        kc = seg(t, COLLAPSE[0] + (i * .05), COLLAPSE[0] + i * .05 + .45)
        d_in = (4 - i) * 0.06 * SLOW                                           # grow: outer first
        kg = clamp((t - GROW[0] - d_in) / (.5 * SLOW))
        if t < GROW[0]:
            s, a = lerp(1, .55, io(kc)), 1 - io(kc)
        else:
            s, a = lerp(.45, 1, back(kg, 1.2)), out(kg)
        st.append((s, a))
    return st

def emblem_frame(t):
    """centre and scale of the emblem group"""
    if t < TO_LEFT[0]:
        big = 1 + .08 * seg(t, GROW[0], GROW[1], out) * (1 - seg(t, *SETTLE))
        return C0, big if t >= GROW[0] else 1.0
    if t < HOME[0]:
        k = seg(t, *TO_LEFT)
        return (lerp(C0[0], C1[0], k), lerp(C0[1], C1[1], k)), lerp(1, S1, k)
    k = seg(t, *HOME)
    return (lerp(C1[0], C0[0], k), lerp(C1[1], C0[1], k)), lerp(S1, 1, k)

def dots(t):
    """angle offset of the dot pair from its diagonal, dot radius scale, halo"""
    ang = -45 * seg(t, *DOTS_FLAT) + 45 * seg(t, *DOTS_BACK)
    spread = 1 + .25 * seg(t, *DOTS_FLAT) - .25 * seg(t, *DOTS_BACK)
    rs = 1 + .35 * seg(t, *DOTS_FLAT, out) - .35 * seg(t, *DOTS_BACK)
    halo = 0
    if PULSE[0] <= t < PULSE[1] + .2:
        x = (t - PULSE[0]) / (PULSE[1] - PULSE[0]); halo = math.sin(math.pi * clamp(x) * 2) ** 2
    return ang, spread, rs, halo

def draw_grid(cr, a):
    if a <= 0: return
    cr.save(); cr.rectangle(661, 241, 598, 598); cr.clip()
    cr.set_source_rgba(0, 0, 0, .125 * a); cr.set_line_width(1)
    for d in GRID: path(cr, d); cr.stroke()
    cr.restore()

def draw_emblem(cr, t):
    (cx, cy), S = emblem_frame(t)
    rings = ring_state(t)
    rot = -12 * (1 - seg(t, GROW[0], GROW[1] + .3 * SLOW, out)) if GROW[0] <= t < GROW[1] + .4 * SLOW else 0
    cr.save(); cr.translate(cx, cy); cr.scale(S, S); cr.rotate(math.radians(rot))
    # echo of the outer ring while growing
    if GROW[0] <= t < GROW[1] + .4 * SLOW:
        for j in (1, 2):
            k = clamp((t - GROW[0] - .1 * j * SLOW) / (.55 * SLOW))
            a = .2 * math.sin(math.pi * k) / j
            if a > 0:
                cr.save(); e = lerp(.8, 1.14 + .08 * j, out(k)); cr.scale(e, e); cr.translate(-C0[0], -C0[1])
                for d, c in PAIRS[4]: cr.set_source_rgba(*c, a); path(cr, d); cr.fill()
                cr.restore()
    for (s, a), pair in zip(rings, PAIRS):
        if a <= 0.001: continue
        cr.save(); cr.scale(s, s); cr.translate(-C0[0], -C0[1])
        cr.push_group()
        for d, c in pair: cr.set_source_rgb(*c); path(cr, d); cr.fill()
        cr.pop_group_to_source(); cr.paint_with_alpha(a); cr.restore()
    # dots
    ang, spread, rs, halo = dots(t)
    for sgn in (-1, 1):
        a0 = math.atan2(DOT_OFF[1], DOT_OFF[0]) + math.radians(ang)
        x, y = sgn * DOT_DIST * spread * math.cos(a0), sgn * DOT_DIST * spread * math.sin(a0)
        if halo > 0:
            cr.arc(x, y, DOT_R * rs * (1 + .9 * halo), 0, 2 * math.pi); cr.set_source_rgba(*PINK, .22 * halo); cr.fill()
        cr.arc(x, y, DOT_R * rs, 0, 2 * math.pi); cr.set_source_rgb(*PINK); cr.fill()
    cr.restore()

def draw_wordmark(cr, t):
    if t < WM_IN or t >= WM_OUT[1] + .3: return
    rnd = random.Random(int(t * 30))            # glitch jitter changes ~30x per second
    for i, (x0, x1) in enumerate(LETTERS):
        a0 = WM_IN + i * .08; k = clamp((t - a0) / .22)
        ko = clamp((t - WM_OUT[0] - (6 - i) * .035) / .18)          # hide: reverse order
        if k <= 0 or ko >= 1: continue
        g = max(1 - k, ko)                                           # glitch amount
        if g <= 0:                                                   # settled letter: draw whole, no slice seams
            cr.save(); cr.rectangle(x0 - 4, 440, x1 - x0 + 8, 230); cr.clip()
            cr.set_source_surface(WM, WM_X, WM_Y); cr.paint(); cr.restore(); continue
        for b in range(8):                                           # horizontal slices
            y0 = 470 + b * 22; h = 22
            if g > 0 and rnd.random() < g * .55: continue            # missing slice
            dx = (rnd.random() - .5) * 46 * g
            cr.save(); cr.rectangle(x0 - 4, y0, x1 - x0 + 8, h); cr.clip()
            cr.set_source_surface(WM, WM_X + dx, WM_Y); cr.paint(); cr.restore()

def frame_at(t):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, OW, OH); cr = cairo.Context(surf)
    cr.set_source_rgb(*BG); cr.paint(); cr.scale(OS, OS)
    draw_grid(cr, 1 - seg(t, *GRID_OUT) + seg(t, *GRID_IN))
    draw_emblem(cr, t)
    draw_wordmark(cr, t)
    surf.flush(); return surf

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "still":
        frame_at(float(sys.argv[2])).write_to_png(sys.argv[3]); sys.exit()
    slug = "nursety"; n = int(round(T * FPS))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{OW}x{OH}", "-r", str(FPS),
           "-i", "-", "-c:v", "ffv1", "-level", "3", "-pix_fmt", "yuv420p", f"master/{slug}.mkv"]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        sf = frame_at(i / FPS); pr.stdin.write(bytes(sf.get_data()))
        if i == 0: sf.write_to_png(f"master/{slug}.png")
    pr.stdin.close(); pr.wait(); print("frames", n, "T", T)
