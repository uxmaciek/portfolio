"""CareTailor cover v2: three page columns (Cover.svg) -> sides slide out, centre grows -> form interaction
(type email, "I'm a" dropdown, JOIN) -> section-by-section scroll to the bottom -> back to the three columns.
All columns drawn from the GoFullPage PDF capture (src/ct/full.png, 2x css).  Usage: python3 ct_cover.py [still T out.png]"""
import cairo, math, subprocess, sys

SRC = "src/ct/"
import os
MOBILE = bool(os.environ.get("MOBILE"))           # portrait 664x720 version (centre of the cover)
W, H, OW, OH, FPS = (996, 1080, 664, 720, 60) if MOBILE else (1920, 1080, 1280, 720, 60)
DX = -(1920 - W) / 2                               # cover layout shift (Cover.svg is 1920 wide)
OS = OW / W
BGC = (1.0, 1.0, 1.0)                                # #FFFFFF (cover background)
YEL = (0.980, 0.808, 0.318); INK = (0.10, 0.10, 0.11); HOV = (1.0, 0.949, 0.761)
PAGE = cairo.ImageSurface.create_from_png(SRC + "full.png")   # 2940 x 12002 (2x of 1470 x 6001 css)
PW, PH = 1470, 6001

def clamp(x): return min(max(x, 0.0), 1.0)
def io(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def out(x): x = clamp(x); return 1 - (1 - x) ** 3
def seg(t, a, b, e=io): return e((t - a) / (b - a))
lerp = lambda a, b, k: a + (b - a) * k
def pulse(t, a, b, r=0.18): return io((t - a) / r) * (1 - io((t - (b - r)) / r))

def rrect(cr, x, y, w, h, r):
    r = max(0, min(r, w / 2, h / 2)); cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2); cr.close_path()

# ---------- cover geometry (Cover.svg) ----------
C0 = 757 / PW                         # css -> canvas scale of the columns on the cover
C1 = (940 if MOBILE else 1500) / PW   # centre column scale when enlarged
LEFT = dict(x=-195 + DX, y=591, h=1944, top=1146.7 / C0)       # rect + page css shown at the rect top
RIGHT = dict(x=1359 + DX, y=-2500, h=3090, top=0)
CENTER_H = 3090

# ---------- timeline ----------
OPEN = (0.5, 1.5)                     # sides out, centre grows
ZIN, ZOUT = (1.45, 2.15), (5.362, 6.05)
ZOOM = 1.55
TYPE = (2.494, 3.24); CLICK_EMAIL, CLICK_DROP, CLICK_OPT, CLICK_JOIN = 2.379, 3.756, 4.501, 5.132
MENU = (3.756, 4.501)
SMAX = PH - H / C1
SCROLL = (5.95, 10.6)                 # one steady scroll to the bottom (eased only at both ends)
RAMP = 0.6
BACK = (11.0, 12.7)
T = 13.1
TYPED = "penny@mail.com"
EMAIL = (83, 813, 380, 55); DROP = (488, 813, 179, 55); JOIN = (680, 811, 137, 58)
MENU_Y, OPT_H = 876, 44

def scroll_at(t):
    a, b = SCROLL
    if t < a: return 0.0
    if t < b:   # constant speed with short sine ramps
        D, r = b - a, RAMP; v = 1 / (D - r)          # normalised top speed
        x = t - a
        if x < r: p = v * (x - r / math.pi * math.sin(math.pi * x / r)) / 2
        elif x > D - r: y = D - x; p = 1 - v * (y - r / math.pi * math.sin(math.pi * y / r)) / 2
        else: p = v * (r / 2 + (x - r))
        return SMAX * p
    return lerp(SMAX, 0, seg(t, *BACK))

def centre_scale(t):
    return lerp(C0, C1, seg(t, *OPEN)) if t < BACK[0] else lerp(C1, C0, seg(t, *BACK))

def cam(t):
    z = 1 + (ZOOM - 1) * (seg(t, *ZIN) - seg(t, *ZOUT))
    F = (W / 2 + (450 - PW / 2) * C1, 841 * C1)
    G = ((W / 2, 540) if MOBILE else (900, 540)); a = (z - 1) / (ZOOM - 1)
    return z, F, (lerp(F[0], G[0], a), lerp(F[1], G[1], a))

def page_to_screen(px, py, t):
    c = centre_scale(t); s = scroll_at(t)
    x, y = W / 2 + (px - PW / 2) * c, (py - s) * c
    z, F, G = cam(t); return ((x - F[0]) * z + G[0], (y - F[1]) * z + G[1])

def draw_column(cr, x, y, w, h, c, top, rad):
    """page column: rect (x,y,w,h) on canvas, page css 'top' at the rect top, scale c."""
    cr.save(); rrect(cr, x, y, w, h, rad); cr.clip()
    cr.translate(x, y - top * c); cr.scale(c / 2, c / 2)
    p = cairo.SurfacePattern(PAGE); p.set_filter(cairo.FILTER_GOOD); cr.set_source(p); cr.paint()
    cr.restore()

def font(cr, w, size): cr.select_font_face(f"MR{w}"); cr.set_font_size(size)

def form_overlays(cr, t):
    """drawn in page css units (cr already transformed to the centre column page space)."""
    if t >= 6.107: return
    def R(r, pad=0): rrect(cr, r[0] - pad, r[1] - pad, r[2] + 2 * pad, r[3] + 2 * pad, 0)
    if t >= TYPE[0]:
        n = int(len(TYPED) * clamp((t - TYPE[0]) / (TYPE[1] - TYPE[0])) + 1e-6)
        cr.set_source_rgb(1, 1, 1); cr.rectangle(EMAIL[0] + 8, EMAIL[1] + 8, EMAIL[2] - 16, EMAIL[3] - 16); cr.fill()
        font(cr, 500, 17); cr.set_source_rgb(*INK); cr.move_to(107, 847); cr.show_text(TYPED[:n])
        if t < CLICK_DROP and (int(t * 2.4) % 2 == 0 or t < TYPE[1]):
            xe = cr.get_current_point()[0]; cr.rectangle(xe + 2, 829, 1.6, 22); cr.fill()
    if t >= CLICK_OPT:
        cr.set_source_rgb(1, 1, 1); cr.rectangle(DROP[0] + 14, DROP[1] + 10, 120, DROP[3] - 20); cr.fill()
        font(cr, 600, 18); cr.set_source_rgb(*INK); cr.move_to(512, 847.5); cr.show_text("Carer")
    for r, a, b in ((EMAIL, CLICK_EMAIL, CLICK_DROP), (DROP, CLICK_DROP, CLICK_OPT + .3)):
        k = pulse(t, a, b, .15)
        if k > 0:
            cr.set_source_rgba(*YEL, k); cr.set_line_width(2.4); rrect(cr, r[0] - 1.5, r[1] - 1.5, r[2] + 3, r[3] + 3, 10); cr.stroke()
    k = pulse(t, CLICK_JOIN - .1, CLICK_JOIN + .35, .12)
    if k > 0: cr.set_source_rgba(0, 0, 0, .10 * k); rrect(cr, *JOIN, 10); cr.fill()
    m = pulse(t, MENU[0], MENU[1] + .18, .18)
    if m > 0:
        cr.save(); cr.translate(0, -8 * (1 - m))
        x, y, w = DROP[0], MENU_Y, DROP[2]; h = 2 * OPT_H + 12
        for i in range(6):
            cr.set_source_rgba(0, 0, 0, .025 * m); rrect(cr, x - i * 1.5, y + 4 - i * .5, w + i * 3, h + i * 2.5, 12 + i); cr.fill()
        cr.set_source_rgba(1, 1, 1, m); rrect(cr, x, y, w, h, 12); cr.fill()
        hov = seg(t, MENU[1] - .35, MENU[1] - .25)
        if hov > 0: cr.set_source_rgba(*HOV, m * hov); rrect(cr, x + 6, y + 6, w - 12, OPT_H, 8); cr.fill()
        font(cr, 500, 16)
        for i, label in enumerate(("Carer", "Looking for care")):
            cr.set_source_rgba(*INK, m); cr.move_to(x + 18, y + 6 + i * OPT_H + 28); cr.show_text(label)
        cr.restore()

def ctr(r, dx=.55, dy=.55): return (r[0] + r[2] * dx, r[1] + r[3] * dy)
CUR = [(1.5, None), (2.322, ctr(EMAIL)), (2.494, ctr(EMAIL)), (3.584, ctr(DROP, .5)), (3.985, ctr(DROP, .5)),
       (4.329, (DROP[0] + 70, MENU_Y + 6 + OPT_H / 2)), (4.616, (DROP[0] + 70, MENU_Y + 6 + OPT_H / 2)),
       (5.075, ctr(JOIN, .5)), (5.419, ctr(JOIN, .5)), (6.222, None)]
OFF = (2050, 1180)
def cursor_at(t):
    pos = lambda i: OFF if CUR[i][1] is None else page_to_screen(*CUR[i][1], CUR[i][0])
    if t <= CUR[0][0] or t >= CUR[-1][0]: return OFF
    for i in range(len(CUR) - 1):
        if t < CUR[i + 1][0]:
            a, b = pos(i), pos(i + 1); k = io((t - CUR[i][0]) / (CUR[i + 1][0] - CUR[i][0]))
            return (lerp(a[0], b[0], k), lerp(a[1], b[1], k))
def click_at(t):
    for c in (CLICK_EMAIL, CLICK_DROP, CLICK_OPT, CLICK_JOIN):
        if c <= t < c + .4: return out((t - c) / .4)
    return 0
def draw_cursor(cr, t):
    x, y = cursor_at(t)
    if x > W + 40: return
    c = click_at(t); cr.save(); cr.translate(x, y)
    if c > 0: cr.arc(0, 0, 18 + 30 * c, 0, 2 * math.pi); cr.set_source_rgba(0, 0, 0, .18 * (1 - c)); cr.fill()
    sz = 44 / 24 * ((1 - .15 * math.sin(math.pi * min(1, c * 2))) if c > 0 else 1)
    cr.scale(sz, sz); cr.translate(-4, -2.5)
    pts = [(4, 2.5), (4, 19), (8.6, 14.8), (11.6, 21.4), (14.4, 20.2), (11.5, 13.7), (17.8, 13.7)]
    cr.move_to(*pts[0]); [cr.line_to(*p) for p in pts[1:]]; cr.close_path()
    cr.set_source_rgb(.07, .07, .07); cr.fill_preserve()
    cr.set_source_rgb(1, 1, 1); cr.set_line_width(1.4); cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.stroke()
    cr.restore()

def frame_at(t):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, OW, OH); cr = cairo.Context(surf)
    cr.set_source_rgb(*BGC); cr.paint(); cr.scale(OS, OS)
    side = seg(t, *OPEN) if t < BACK[0] else 1 - seg(t, *BACK)
    z, F, G = cam(t)
    cr.save(); cr.translate(G[0], G[1]); cr.scale(z, z); cr.translate(-F[0], -F[1])
    # side columns slide out / back in
    if side < 1:
        draw_column(cr, LEFT["x"] - 820 * side, LEFT["y"], 757, LEFT["h"], C0, LEFT["top"], 4)
        draw_column(cr, RIGHT["x"] + 640 * side, RIGHT["y"], 757, RIGHT["h"], C0, RIGHT["top"], 4)
    # centre column
    c = centre_scale(t); s = scroll_at(t)
    x = W / 2 - PW / 2 * c
    draw_column(cr, x, -s * c, PW * c, PH * c, c, 0, 4 * c / C0)
    cr.save(); cr.rectangle(x, 0, PW * c, H); cr.clip()
    cr.translate(x, -s * c); cr.scale(c, c); form_overlays(cr, t); cr.restore()
    cr.restore()
    draw_cursor(cr, t)
    surf.flush(); return surf

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "still":
        frame_at(float(sys.argv[2])).write_to_png(sys.argv[3]); sys.exit()
    slug = "caretailor-m" if MOBILE else "caretailor"; n = int(round(T * FPS))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{OW}x{OH}", "-r", str(FPS),
           "-i", "-", "-c:v", "ffv1", "-level", "3", "-pix_fmt", "yuv420p", f"master/{slug}.mkv"]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        sf = frame_at(i / FPS); pr.stdin.write(bytes(sf.get_data()))
        if i == 0: sf.write_to_png(f"master/{slug}.png")
    pr.stdin.close(); pr.wait(); print("frames", n, "T", T)
