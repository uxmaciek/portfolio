"""CareTailor cover from the live site (GoFullPage capture):
form interaction (type email, open the "I'm a" dropdown, pick an option, JOIN) -> section-by-section scroll
with highlighted cards -> toggle switch -> Join Waitlist -> back to top.
Usage: python3 caretailor_live.py [still T out.png]"""
import cairo, math, subprocess, sys
sys.path.insert(0, ".")
from engine import shadow_surface, SHADOW, rrect

SRC = "src/ct/"
W, H, OW, OH, FPS = 1920, 1080, 1280, 720, 60
OS = OW / W
BGC = (1.0, 0.949, 0.761)                     # #FFF2C2 (same as the previous CareTailor cover)
YEL = (0.980, 0.808, 0.318)                   # #FACE51 buttons
INK = (0.10, 0.10, 0.11)

# ---------- easing / helpers ----------
def clamp(x): return min(max(x, 0.0), 1.0)
def io(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def out(x): x = clamp(x); return 1 - (1 - x) ** 3
def seg(t, a, b, e=io): return e((t - a) / (b - a))
lerp = lambda a, b, k: a + (b - a) * k
def pulse(t, a, b, r=0.18):        # 0 -> 1 -> 0 between a and b with ramps r
    return io((t - a) / r) * (1 - io((t - (b - r)) / r))

# ---------- browser + page geometry ----------
BW = 1500; BK = BW / 1440; BX = (W - BW) / 2; BH = (44 + 900) * BK; BY = (H - BH) / 2
VX, VY = BX, BY + 44 * BK                     # viewport origin (canvas)
CSS = 1440 / 1470 * BK                        # canvas px per page css px (page captured at 1470 css)
VIEW_CSS = 900 * 1470 / 1440                  # viewport height in css px
PAGE = cairo.ImageSurface.create_from_png(SRC + "full.png")   # 2940 x 12002 = 2x css
PAGE_H = 6001
SMAX = PAGE_H - VIEW_CSS
SHAD, SPAD = shadow_surface(int(BW * OS), int(BH * OS), 16 * BK * OS, [(d * BK * OS, b * BK * OS, a) for d, b, a in SHADOW])

# page elements (css px)
EMAIL = (83, 813, 380, 55); DROP = (488, 813, 179, 55); JOIN = (680, 811, 137, 58)
MENU_Y, OPT_H = 876, 44
CARERS = [(75, 1447, 322, 284), (405, 1447, 322, 284), (75, 1740, 652, 284)]
FAMS = [(743, 2425, 652, 284), (743, 2718, 322, 284), (1073, 2718, 322, 284)]
PERSONAL = (521, 3226, 428, 662)
TOGGLE = (860, 3486, 45.5, 26.5)
WAITBTN = (869, 5554, 205, 59)

# ---------- timeline ----------
STOPS = [(0.0, 0), (0.4, 0), (1.2, 300), (4.6, 300), (5.5, 1144), (7.0, 1144), (7.8, 2100), (9.3, 2100), (10.1, 3036),
         (11.8, 3036), (12.8, SMAX), (13.7, SMAX), (14.8, 0)]
T = 15.2
def scroll_at(t):
    for (t0, s0), (t1, s1) in zip(STOPS, STOPS[1:]):
        if t < t1: return lerp(s0, s1, io((t - t0) / (t1 - t0)) if t1 > t0 else 1)
    return STOPS[-1][1]

ZOOM = 1.55
def cam_at(t):
    z = 1 + (ZOOM - 1) * (seg(t, 0.4, 1.2) - seg(t, 4.2, 4.9))
    F = (VX + 450 * CSS, VY + (841 - 300) * CSS)   # hero form centre at scroll 300
    G = (900, 520)
    a = (z - 1) / (ZOOM - 1)
    return z, F, (lerp(F[0], G[0], a), lerp(F[1], G[1], a))
def to_screen(px, py, t, scroll=None):
    """page css -> screen (camera applied)"""
    s = scroll_at(t) if scroll is None else scroll
    cx, cy = VX + px * CSS, VY + (py - s) * CSS
    z, F, G = cam_at(t)
    return ((cx - F[0]) * z + G[0], (cy - F[1]) * z + G[1])

TYPED = "penny@mail.com"
TYPE = (1.45, 2.15)
CLICK_EMAIL, CLICK_DROP, CLICK_OPT, CLICK_JOIN = 1.35, 2.75, 3.45, 4.05
MENU = (2.75, 3.45)
CLICK_TOG, CLICK_WAIT = 10.6, 13.35
HL = [(c, 5.55 + i * 0.48, 5.55 + (i + 1) * 0.48 + .05) for i, c in enumerate(CARERS)] + \
     [(c, 7.85 + i * 0.48, 7.85 + (i + 1) * 0.48 + .05) for i, c in enumerate(FAMS)] + \
     [(PERSONAL, 10.65, 11.65)]

def ctr(r, dx=0.6, dy=0.55): return (r[0] + r[2] * dx, r[1] + r[3] * dy)
# cursor keyframes: (time, page-css point or None for off-screen)
CUR = [(0.4, None), (1.3, ctr(EMAIL, .55)), (1.45, ctr(EMAIL, .55)), (2.6, ctr(DROP, .5)),
       (2.95, ctr(DROP, .5)), (3.3, (DROP[0] + 70, MENU_Y + 6 + OPT_H / 2)), (3.55, (DROP[0] + 70, MENU_Y + 6 + OPT_H / 2)),
       (3.95, ctr(JOIN, .5)), (4.3, ctr(JOIN, .5))]
for c, a, b in HL[:6]: CUR += [(a + .1, ctr(c)), (b - .12, ctr(c, .62, .57))]
CUR += [(10.5, ctr(TOGGLE, .5, .5)), (10.75, ctr(TOGGLE, .5, .5)), (11.6, ctr(PERSONAL, .55, .75)),
        (13.25, ctr(WAITBTN, .5)), (13.6, ctr(WAITBTN, .52)), (14.6, None)]
OFF = (2050, 1180)
def cursor_at(t):
    def pos(i):
        tk, p = CUR[i]
        return OFF if p is None else to_screen(p[0], p[1], tk)
    if t <= CUR[0][0]: return OFF
    for i in range(len(CUR) - 1):
        if t < CUR[i + 1][0]:
            a, b = pos(i), pos(i + 1); k = io((t - CUR[i][0]) / (CUR[i + 1][0] - CUR[i][0]))
            return (lerp(a[0], b[0], k), lerp(a[1], b[1], k))
    return OFF
def click_at(t):
    for c in (CLICK_EMAIL, CLICK_DROP, CLICK_OPT, CLICK_JOIN, CLICK_TOG, CLICK_WAIT):
        if c <= t < c + .4: return out((t - c) / .4)
    return 0

# ---------- drawing ----------
def font(cr, w, size): cr.select_font_face(f"MR{w}"); cr.set_font_size(size)

def draw_page(cr, s):
    cr.save(); cr.translate(VX, VY - s * CSS); cr.scale(CSS / 2, CSS / 2)
    p = cairo.SurfacePattern(PAGE); p.set_filter(cairo.FILTER_GOOD); cr.set_source(p); cr.paint(); cr.restore()

def css_rect(cr, r, s, rad=0, pad=0):
    x, y, w, h = r
    rrect(cr, VX + (x - pad) * CSS, VY + (y - pad - s) * CSS, (w + 2 * pad) * CSS, (h + 2 * pad) * CSS, rad * CSS)

def overlays(cr, t, s):
    # --- hero form state (reset once the hero is off screen) ---
    form_live = t < 6.0
    if form_live and t >= TYPE[0]:
        n = int(len(TYPED) * clamp((t - TYPE[0]) / (TYPE[1] - TYPE[0])) + 1e-6)
        cr.set_source_rgb(1, 1, 1); css_rect(cr, (EMAIL[0] + 8, EMAIL[1] + 8, EMAIL[2] - 16, EMAIL[3] - 16), s); cr.fill()
        font(cr, 500, 17 * CSS); cr.set_source_rgb(*INK)
        cr.move_to(VX + 107 * CSS, VY + (847 - s) * CSS); cr.show_text(TYPED[:n])
        if t < CLICK_DROP and (int(t * 2.4) % 2 == 0 or t < TYPE[1]):   # caret
            xe = cr.get_current_point()[0]
            cr.rectangle(xe + 2 * CSS, VY + (829 - s) * CSS, 1.6 * CSS, 22 * CSS); cr.fill()
    if form_live and t >= CLICK_OPT:
        cr.set_source_rgb(1, 1, 1); css_rect(cr, (DROP[0] + 14, DROP[1] + 10, 120, DROP[3] - 20), s); cr.fill()
        font(cr, 600, 18 * CSS); cr.set_source_rgb(*INK)
        cr.move_to(VX + 512 * CSS, VY + (847.5 - s) * CSS); cr.show_text("Carer")
    # focus rings
    if form_live:
        for r, a, b in ((EMAIL, CLICK_EMAIL, CLICK_DROP), (DROP, CLICK_DROP, CLICK_OPT + .3)):
            k = pulse(t, a, b, .15)
            if k > 0:
                cr.set_source_rgba(*YEL, k); cr.set_line_width(2.4 * CSS); css_rect(cr, r, s, 10, 1.5); cr.stroke()
        # JOIN press
        k = pulse(t, CLICK_JOIN - .1, CLICK_JOIN + .35, .12)
        if k > 0: cr.set_source_rgba(0, 0, 0, .10 * k); css_rect(cr, JOIN, s, 10); cr.fill()
    # dropdown menu
    m = pulse(t, MENU[0], MENU[1] + .18, .18)
    if form_live and m > 0:
        cr.save()
        x, y, w = DROP[0], MENU_Y, DROP[2]; h = 2 * OPT_H + 12
        cr.translate(0, -8 * CSS * (1 - m))
        for i in range(6):   # soft shadow
            cr.set_source_rgba(0, 0, 0, .025 * m); css_rect(cr, (x - i * 1.5, y + 4 - i * .5, w + i * 3, h + i * 2.5), s, 12 + i); cr.fill()
        cr.set_source_rgba(1, 1, 1, m); css_rect(cr, (x, y, w, h), s, 12); cr.fill()
        hov = seg(t, 3.25, 3.35)
        if hov > 0:
            cr.set_source_rgba(*BGC, m * hov); css_rect(cr, (x + 6, y + 6, w - 12, OPT_H), s, 8); cr.fill()
        font(cr, 500, 16 * CSS)
        for i, label in enumerate(("Carer", "Looking for care")):
            cr.set_source_rgba(*INK, m); cr.move_to(VX + (x + 18) * CSS, VY + (y + 6 + i * OPT_H + 28 - s) * CSS); cr.show_text(label)
        cr.restore()
    # --- toggle (benefits), reset after leaving the section ---
    if 10.0 < t < 12.6:
        k = seg(t, CLICK_TOG, CLICK_TOG + .28)
        x, y, w, h = TOGGLE
        gray = (156 / 255,) * 3
        cr.set_source_rgb(1, 1, 1); css_rect(cr, (x - 2, y - 2, w + 4, h + 4), s, (h + 4) / 2); cr.fill()
        cr.set_source_rgb(*[lerp(gray[i], YEL[i], k) for i in range(3)]); css_rect(cr, TOGGLE, s, h / 2); cr.fill()
        r = h / 2 - 2.2; cx = lerp(x + h / 2, x + w - h / 2, k); cy = y + h / 2
        cr.arc(VX + cx * CSS, VY + (cy - s) * CSS, r * CSS, 0, 2 * math.pi); cr.set_source_rgb(1, 1, 1); cr.fill()
    # --- Join Waitlist hover/press ---
    k = pulse(t, 13.2, 13.95, .15)
    if k > 0:
        cr.set_source_rgba(0, 0, 0, .07 * k + .06 * pulse(t, CLICK_WAIT - .08, CLICK_WAIT + .3, .1)); css_rect(cr, WAITBTN, s, 10); cr.fill()

def highlights(cr, t, s):
    for r, a, b in HL:
        k = pulse(t, a, b, .2)
        if k <= 0: continue
        x, y, w, h = r
        # dim the rest of the viewport
        cr.save(); cr.rectangle(VX, VY, BW, 900 * BK); css_rect(cr, r, s, 16)
        cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); cr.set_source_rgba(0.12, 0.09, 0.0, .12 * k); cr.fill(); cr.restore()
        # lift the card
        sc = 1 + .035 * k; cxp, cyp = VX + (x + w / 2) * CSS, VY + (y + h / 2 - s) * CSS
        cr.save(); cr.translate(cxp, cyp); cr.scale(sc, sc); cr.translate(-cxp, -cyp - 4 * k)
        for i in range(8):
            cr.set_source_rgba(0.25, 0.18, 0.0, .022 * k); css_rect(cr, (x - i * 1.6, y + 6 - i * .6, w + i * 3.2, h + i * 3.6), s, 16 + i * 1.6); cr.fill()
        css_rect(cr, r, s, 16); cr.clip()
        draw_page(cr, s)
        cr.restore()
        # yellow outline
        cr.save(); cr.translate(cxp, cyp); cr.scale(sc, sc); cr.translate(-cxp, -cyp - 4 * k)
        cr.set_source_rgba(*YEL, k); cr.set_line_width(2.5 * CSS); css_rect(cr, r, s, 16); cr.stroke(); cr.restore()

def draw_cursor(cr, t):
    x, y = cursor_at(t); c = click_at(t)
    cr.save(); cr.translate(x, y)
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
    cr.set_source_rgb(*BGC); cr.paint()
    cr.scale(OS, OS)
    s = scroll_at(t)
    z, F, G = cam_at(t)
    cr.save(); cr.translate(G[0], G[1]); cr.scale(z, z); cr.translate(-F[0], -F[1])
    # browser
    cr.save(); cr.translate(BX, BY); cr.scale(1 / OS, 1 / OS); cr.set_source_surface(SHAD, -SPAD, -SPAD); cr.paint(); cr.restore()
    rrect(cr, BX, BY, BW, BH, 16 * BK); cr.save(); cr.clip()
    cr.set_source_rgb(.965, .965, .97); cr.paint()
    for i in range(3):
        cr.arc(BX + (26 + i * 20) * BK, BY + 22 * BK, 6 * BK, 0, 2 * math.pi); cr.set_source_rgb(.82, .82, .84); cr.fill()
    rrect(cr, BX + 540 * BK, BY + 12 * BK, 360 * BK, 20 * BK, 10 * BK); cr.set_source_rgb(.91, .91, .925); cr.fill()
    cr.rectangle(VX, VY, BW, 900 * BK); cr.clip()
    draw_page(cr, s)
    overlays(cr, t, s)
    highlights(cr, t, s)
    cr.restore()
    rrect(cr, BX + .5, BY + .5, BW - 1, BH - 1, 16 * BK); cr.set_source_rgba(0, 0, 0, .08); cr.set_line_width(1.6 * BK); cr.stroke()
    cr.restore()
    draw_cursor(cr, t)
    surf.flush(); return surf

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "still":
        frame_at(float(sys.argv[2])).write_to_png(sys.argv[3]); sys.exit()
    slug = "caretailor"; n = int(round(T * FPS))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{OW}x{OH}", "-r", str(FPS),
           "-i", "-", "-c:v", "ffv1", "-level", "3", "-pix_fmt", "yuv420p", f"master/{slug}.mkv"]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        sf = frame_at(i / FPS); pr.stdin.write(bytes(sf.get_data()))
        if i == 0: sf.write_to_png(f"master/{slug}.png")
    pr.stdin.close(); pr.wait(); print("frames", n, "T", T)
