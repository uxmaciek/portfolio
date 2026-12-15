"""BrandSnag cover: emblem card -> light theme -> wordmark -> full website -> scroll to footer -> zoom on footer logo -> emblem.
Usage: python3 brandsnag.py [still T out.png]"""
import cairo, math, re, subprocess, sys

SRC = "src/bs/"
import os
MOBILE = bool(os.environ.get("MOBILE"))           # portrait 664x720 version
W, H, OW, OH, FPS = (996, 1080, 664, 720, 60) if MOBILE else (1920, 1080, 1280, 720, 60)
DX = -(1920 - W) / 2
OS = OW / W

# ---------- svg paths ----------
def paths(file):
    txt = open(SRC + file).read()
    return [(d, f) for d, f in re.findall(r'<path d="([^"]+)" fill="(#[0-9A-Fa-f]{6})"', txt)]
EMB = [d for d, _ in paths("1.svg")]                 # 4 emblem shapes (500 box)
WORD = [d for d, _ in paths("3.svg")[4:]]            # B r a n d | S n a g
BRAND, SNAG = WORD[:5], WORD[5:]
def tok(d): return re.findall(r"[MLHVCZ]|-?\d*\.?\d+(?:e-?\d+)?", d)
CACHE = {}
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

def hexc(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
DARK = dict(card="#40254A", emb=["#F4EAFD", "#EFD6FC", "#FDFBFE", "#D9BAE5"], brand="#F4EAFD", snag="#FDFBFE")
LIGHT = dict(card="#FEFBFB", emb=["#715379", "#583C61", "#8A6A92", "#40254A"], brand="#40254A", snag="#715379")
def mix(a, b, k): a, b = hexc(a), hexc(b); return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))

# ---------- easing ----------
def clamp(x): return min(max(x, 0.0), 1.0)
def io(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def out(x): x = clamp(x); return 1 - (1 - x) ** 3
def seg(t, a, b, e=io): return e((t - a) / (b - a))
lerp = lambda a, b, k: a + (b - a) * k
def glerp(a, b, k): return a * (b / a) ** k

# ---------- assets ----------
BG = cairo.ImageSurface.create_from_png(SRC + "bg.png")
SITE = cairo.ImageSurface.create_from_png(SRC + "site2x.png")   # 2880 x 10872 (2x of 1440 x 5436)
P = W / 1440                         # full-bleed page scale (page px -> canvas px)
VIEW_H = H / P                       # 810 page px visible
SCROLL_MAX = 5436 - VIEW_H
LS = 0.1003                          # design units -> page px for the logo in header/footer
HEAD = ((112 - 90 * LS) * P, (24 - 90 * LS) * P, LS * P)                 # header logo frame (ox, oy, s) at scroll 0
def foot_frame(scroll): return ((112 - 90 * LS) * P, (4720 - 90 * LS - scroll) * P, LS * P)
FOOT_TOP = 4656

S0 = (710.0 + DX, 290.0, 1.0)             # emblem card (cover)
S1 = ((48.0, 540 - 250 * 900 / 2128, 900 / 2128) if MOBILE else (130.0, 345.0, 0.78))            # wordmark card (2128 x 500 design)
ES_LIGHT = 0.8849                    # emblem scale inside the wordmark card (3.svg)

# ---------- timeline ----------
TH = (0.5, 1.2)        # dark -> light theme
EX = (1.2, 2.4)        # square -> wordmark card
SI = (2.8, 4.0)        # card -> full website, logo -> header
SC = (4.3, 7.4)        # scroll to footer
SW = (7.85, 8.1)       # page footer logo -> vector logo (during the zoom start)
ZM = (7.85, 9.35)      # zoom on the footer logo -> dark wordmark card
CO = (9.8, 11.0)       # wordmark out -> emblem card
T = 11.6

def rrect(cr, x, y, w, h, r):
    r = max(0, min(r, w / 2, h / 2))
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()

def logo(cr, frame, theme, es, word_a, word_dx, alpha=1.0):
    """theme: 0 dark .. 1 light; frame=(ox, oy, s) maps 500-box design units to canvas."""
    ox, oy, s = frame
    cr.save(); cr.translate(ox, oy); cr.scale(s, s)
    cr.push_group()
    cr.save(); cr.translate(90, 90); cr.scale(es, es); cr.translate(-90, -90)
    for d, a, b in zip(EMB, DARK["emb"], LIGHT["emb"]):
        cr.set_source_rgb(*mix(a, b, theme)); path(cr, d); cr.fill()
    cr.restore()
    if word_a > 0:
        cr.push_group(); cr.translate(word_dx, 0)
        for group, a, b in ((BRAND, DARK["brand"], LIGHT["brand"]), (SNAG, DARK["snag"], LIGHT["snag"])):
            cr.set_source_rgb(*mix(a, b, theme))
            for d in group: path(cr, d)
            cr.fill()
        cr.pop_group_to_source(); cr.paint_with_alpha(word_a)
    cr.pop_group_to_source(); cr.paint_with_alpha(alpha)
    cr.restore()

def page(cr, A, scroll, alpha):
    """draw the website; A=(ox, oy, s) camera applied on top of full-bleed placement."""
    if alpha <= 0: return
    ox, oy, s = A
    cr.save(); cr.translate(ox, oy); cr.scale(s, s)
    cr.translate(0, -scroll * P); cr.scale(P / 2, P / 2)
    pat = cairo.SurfacePattern(SITE); pat.set_filter(cairo.FILTER_GOOD)
    cr.set_source(pat); cr.paint_with_alpha(alpha)
    cr.restore()

def card_geom(frame, wd, hd=500):
    ox, oy, s = frame; return ox, oy, wd * s, hd * s, 24 * s

def frame_at(t):
    theme = seg(t, *TH)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, OW, OH); cr = cairo.Context(surf)
    cr.scale(OS, OS)
    cr.save(); cr.translate(DX, 0)
    bgp = cairo.SurfacePattern(BG); bgp.set_filter(cairo.FILTER_GOOD); cr.set_source(bgp); cr.paint()
    cr.restore()

    if t < SI[0]:
        # 1-2: emblem card, theme swap, expand to the wordmark card
        x = (t - EX[0]) / (EX[1] - EX[0])
        kw = io(x); kp = io((x - 0.2) / 0.8)
        fr = (lerp(S0[0], S1[0], kp), lerp(S0[1], S1[1], kp), lerp(S0[2], S1[2], kp))
        wd = lerp(500, 2128, kw)
        es = lerp(1.0, ES_LIGHT, io(x))
        wa = seg(t, EX[0] + 0.35, EX[1]); wdx = -90 * (1 - out((t - EX[0] - 0.3) / 0.9))
        gx, gy, gw, gh, r = card_geom(fr, wd)
        cr.set_source_rgb(*mix(DARK["card"], LIGHT["card"], theme)); rrect(cr, gx, gy, gw, gh, r); cr.fill()
        cr.save(); rrect(cr, gx, gy, gw, gh, r); cr.clip()
        logo(cr, fr, theme, es, wa, wdx); cr.restore()
    elif t < SC[1] + 0.05 or t < SW[0]:
        # 3-4: card grows into the full website, logo lands in the header, then scroll
        k = seg(t, *SI)
        gx0, gy0, gw0, gh0, r0 = card_geom(S1, 2128)
        rx0, ry0, rx1, ry1 = lerp(gx0, -40, k), lerp(gy0, -40, k), lerp(gx0 + gw0, W + 40, k), lerp(gy0 + gh0, H + 40, k)
        cr.set_source_rgb(*hexc(LIGHT["card"])); rrect(cr, rx0, ry0, rx1 - rx0, ry1 - ry0, lerp(r0, 0, k)); cr.fill()
        sc = SCROLL_MAX * seg(t, *SC)
        cr.save(); rrect(cr, rx0, ry0, rx1 - rx0, ry1 - ry0, lerp(r0, 0, k)); cr.clip()
        page(cr, (0, 0, 1), sc, seg(t, SI[0] + 0.3, SI[1] - 0.1))
        cr.restore()
        fr = (lerp(S1[0], HEAD[0], k), lerp(S1[1], HEAD[1], k), glerp(S1[2], HEAD[2], k))
        la = 1 - seg(t, SI[1] - 0.15, SI[1] + 0.25)
        if la > 0: logo(cr, (fr[0], fr[1] - sc * P, fr[2]), 1.0, ES_LIGHT, 1.0, 0, la)
    else:
        # 5-6: footer -> zoom on the logo -> dark wordmark card -> emblem card
        if t < CO[0]:
            k = seg(t, *ZM)
            F = foot_frame(SCROLL_MAX)
            fr = (lerp(F[0], S1[0], k), lerp(F[1], S1[1], k), glerp(F[2], S1[2], k))
            cs = fr[2] / F[2]; A = (fr[0] - F[0] * cs, fr[1] - F[1] * cs, cs)     # camera
            sw = seg(t, *SW)
            # footer panel (in camera space) shrinking into the card - drawn under the page
            fy = (FOOT_TOP - SCROLL_MAX) * P
            px0, py0, px1, py1 = A[0] + (-40) * cs, A[1] + fy * cs, A[0] + (W + 40) * cs, A[1] + (H + 40) * cs
            gx, gy, gw, gh, r = card_geom(S1, 2128)
            kk = io((k - 0.15) / 0.85)
            qx0, qy0, qx1, qy1 = lerp(px0, gx, kk), lerp(py0, gy, kk), lerp(px1, gx + gw, kk), lerp(py1, gy + gh, kk)
            cr.set_source_rgb(*hexc(DARK["card"]))
            rrect(cr, qx0, qy0, qx1 - qx0, qy1 - qy0, lerp(0, r, kk)); cr.fill()
            page(cr, A, SCROLL_MAX, 1 - seg(t, ZM[0] + 0.35, ZM[0] + 0.95))
            # hide the page's own logo under the vector one
            lx, ly, ls = fr
            cr.set_source_rgba(*hexc(DARK["card"]), sw)
            cr.rectangle(lx + 60 * ls, ly + 60 * ls, 2020 * ls, 400 * ls); cr.fill()
            cr.save(); rrect(cr, qx0, qy0, qx1 - qx0, qy1 - qy0, lerp(0, r, kk)); cr.clip()   # logo stays on the dark panel
            logo(cr, fr, 0.0, 1.0, 1.0, 0, sw); cr.restore()
        else:
            x = (t - CO[0]) / (CO[1] - CO[0])
            kw = io((x - 0.1) / 0.9); kp = io(x * 1.0)
            fr = (lerp(S1[0], S0[0], kp), lerp(S1[1], S0[1], kp), lerp(S1[2], S0[2], kp))
            wd = lerp(2128, 500, kw)
            wa = 1 - seg(t, CO[0], CO[0] + 0.7); wdx = -90 * io((t - CO[0]) / 0.8)
            gx, gy, gw, gh, r = card_geom(fr, wd)
            cr.set_source_rgb(*hexc(DARK["card"])); rrect(cr, gx, gy, gw, gh, r); cr.fill()
            cr.save(); rrect(cr, gx, gy, gw, gh, r); cr.clip()
            logo(cr, fr, 0.0, 1.0, wa, wdx); cr.restore()
    surf.flush()
    return surf

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "still":
        frame_at(float(sys.argv[2])).write_to_png(sys.argv[3]); sys.exit()
    slug = "brandsnag-m" if MOBILE else "brandsnag"; n = int(round(T * FPS))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{OW}x{OH}", "-r", str(FPS),
           "-i", "-", "-c:v", "ffv1", "-level", "3", "-pix_fmt", "yuv420p", f"master/{slug}.mkv"]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        s = frame_at(i / FPS); pr.stdin.write(bytes(s.get_data()))
        if i == 0: s.write_to_png(f"master/{slug}.png")
    pr.stdin.close(); pr.wait(); print("frames", n, "T", T)
