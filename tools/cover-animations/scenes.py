"""Scene definitions for all portfolio covers. Every scene starts and ends on its resting
composition (frame 0 = poster), so the static cover and the first video frame are identical."""
from engine import *

S = 1920 / 591            # card units (Figma covers 591x332) -> design px
OY = (1080 - 332 * S) / 2
def C(v): return v * S
def Y(v): return v * S + OY

def card_point(browser_x, browser_y, w, src_w, sx, sy):
    """design coords of a point (sx, sy) in a browser screen image of width src_w"""
    k = w / 1440; f = w / src_w
    return browser_x + sx * f, browser_y + 44 * k + sy * f

SCENES = {}
def scene(fn): SCENES[fn.__name__] = fn; return fn

# 1 ── Bankier Notowania: full page scroll → window exits → returns zoomed on the chart → zoom out
@scene
def bankier_notowania():
    D = 5712 - 1000
    b = Browser(226, 59, 1468, Screens(["bankier-d.png"], scroll={0: Track([(0, 0), (6.0, D, "io"), (6.8, D), (6.81, 0, "hold")])}),
                zoom_max=2.2,
                ty=Track([(0, 0), (6.0, 0), (6.8, -1300, "in"), (6.81, 40, "hold"), (7.8, 0, "out")]),
                op=Track([(0, 1), (6.8, 1), (6.81, 0, "hold"), (7.8, 1, "out")]))
    K, TX, TY = 2.2, 27.0, 111.4
    cam = dict(k=Track([(0, 1), (6.8, 1), (6.81, K, "hold"), (8.8, K), (10.2, 1, "io")]),
               tx=Track([(0, 0), (6.8, 0), (6.81, TX, "hold"), (7.8, TX), (8.8, TX + 40, "linear"), (10.2, 0, "io")]),
               ty=Track([(0, 0), (6.8, 0), (6.81, TY, "hold"), (8.8, TY), (10.2, 0, "io")]))
    return Scene("bankier-notowania", "#EDF0F4", 10.2, [b], cam)

# 2 ── Bankier Smart: wheel carousel of mobile screens (Figma "Anim · Bankier Smart"), steps left one by one;
#      the centred screen is fully visible, the others are dimmed. 7 steps = full loop.
@scene
def bankier_smart():
    slots = [(-447.9, 879.1, 30), (7.6, 691.5, 20), (500.4, 576.3, 10), (990.1, 537.5, 0),
             (1479.4, 576.3, -10), (1960.6, 691.5, -20), (2428.1, 879.1, -30)]
    names = [f"sm-{i}.png" for i in range(7)]
    HOLD, MOVE = 0.9, 0.8
    keys = [(0, 0)]
    for k in range(7):
        t0 = k * (HOLD + MOVE)
        keys += [(t0 + HOLD, k), (t0 + HOLD + MOVE, k + 1, "io")]
    wheel = Wheel(slots, names, 375, 815, 16, Track(keys), dim=.42)
    slide = Rect(52, 29, 1816, 1021, "#056AD7")
    return Scene("bankier-smart", "#FFFFFF", 7 * (HOLD + MOVE), [slide, wheel])   # screens overlap the slide; only the frame edge clips

# 3 ── Puls Biznesu: desktop + mobile read the news side by side, then return to the top
@scene
def puls_biznesu():
    b = Browser(169, 189, 1183, Screens(["pb-d.png"], scroll={0: Track([(0, 0), (0.3, 0), (5.0, 3600, "io"), (5.6, 3600), (7.4, 0, "io")])}))
    p = Phone(1403, 170, 351, Screens(["pb-m.png"], scroll={0: Track([(0, 0), (0.6, 0), (5.2, 2800, "io"), (5.8, 2800), (7.6, 0, "io")])}),
              ty=Track([(0, 0), (7.7, 0), (8.1, -28, "out"), (8.7, 0, "io")]))
    return Scene("puls-biznesu", "#F3EBE7", 9.2, [b, p])

# 4 ── PB Konferencje: front window scrolls, the two windows swap places, detail page scrolls, swap back
@scene
def pb_konferencje():
    dx, dy = 519.5, 274.3
    b1 = Browser(669, 364, 1137, Screens(["pbk-d.png"], scroll={0: Track([(0, 0), (0.4, 0), (3.4, 2600, "io"), (3.8, 2600), (4.8, 0, "io")])}),
                 z=Track([(0, 1), (4.3, 0, "hold"), (7.9, 1, "hold")]),
                 tx=Track([(0, 0), (3.8, 0), (4.8, -dx, "io"), (7.4, -dx), (8.4, 0, "io")]),
                 ty=Track([(0, 0), (3.8, 0), (4.8, -dy, "io"), (7.4, -dy), (8.4, 0, "io")]),
                 s=Track([(0, 1), (3.8, 1), (4.8, 1072 / 1137, "io"), (7.4, 1072 / 1137), (8.4, 1, "io")]))
    b2 = Browser(182, 111, 1072, Screens(["pbk-d2.png"], scroll={0: Track([(0, 0), (5.0, 0), (6.8, 1500, "io"), (7.2, 1500), (8.4, 0, "io")])}),
                 z=Track([(0, 0), (4.3, 1, "hold"), (7.9, 0, "hold")]),
                 tx=Track([(0, 0), (3.8, 0), (4.8, dx, "io"), (7.4, dx), (8.4, 0, "io")]),
                 ty=Track([(0, 0), (3.8, 0), (4.8, dy, "io"), (7.4, dy), (8.4, 0, "io")]),
                 s=Track([(0, 1), (3.8, 1), (4.8, 1137 / 1072, "io"), (7.4, 1137 / 1072), (8.4, 1, "io")]))
    return Scene("pb-konferencje", "#11131C", 9.0, [b2, b1])

# 5 ── BrandSnag: logo pops and flips to its light variant, the landing page scrolls
@scene
def brandsnag():
    t = Tile(188, 351.6, 377, ["bsn-logo.png", "bsn-logo2.png"], 78,
             idx=Track([(0, 0), (0.5, 0), (1.0, 1, "io"), (6.0, 1), (6.6, 0, "io")]),
             s=Track([(0, 1), (0.3, 1), (0.65, 1.08, "out"), (1.2, 1, "spring")]),
             rot=Track([(0, 0), (6.0, 0), (6.45, -6, "io"), (7.0, 0, "spring")]))
    b = Browser(695, 202, 1364, Screens(["bsn-d.png"], scroll={0: Track([(0, 0), (1.0, 0), (5.6, 3300, "io"), (6.0, 3300), (8.0, 0, "io")])}))
    return Scene("brandsnag", "#EEEAF3", 9.0, [b, t])

# 6 ── Pawbase: three phones pop one after another while the onboarding screens rotate
@scene
def pawbase():
    xs = [339.5, 781.3, 1223.1]; ys = [Y(92), Y(56), Y(92)]
    names = ["pw-m1.png", "pw-m2.png", "pw-m3.png"]
    objs = []
    for i in range(3):
        d = i * 0.12
        starts = [1.5 + d, 3.9 + d, 6.3 + d]
        idx = [(0, i)]; sk = [(0, 1)]; tyk = [(0, 0), (0.3 + i * .15, 0), (0.65 + i * .15, -46, "out"), (1.15 + i * .15, 0, "spring")]
        for n, s0 in enumerate(starts):
            idx += [(s0, i + n), (s0 + .7, i + n + 1, "io")]
            sk += [(s0, 1), (s0 + .3, 1.05, "out"), (s0 + .8, 1, "spring")]
        objs.append(Phone(xs[i], ys[i], 357, Screens(names, idx=Track(idx), mode="slide", bg="#F5F4F2"), short=True,
                          s=Track(sk), ty=Track(tyk)))
    return Scene("pawbase", "#E9EFFA", 8.0, objs)

# 7 ── CareTailor: cursor finds a carer, camera zooms, card lifts, click opens the profile, back to list
@scene
def caretailor():
    bx, by, bw = 273, 189.8, 1689
    k = bw / 1440
    br = Browser(bx, by, bw, Screens(["ct-list.png", "ct-detail.png"], idx=Track([(0, 0), (3.5, 0), (4.1, 1, "io"), (6.8, 1), (7.4, 2, "io")])),
                 zoom_max=2.4)
    cx, cy = card_point(bx, by, bw, 1440, 668, 299)
    cs = 160 * k
    crop = Crop("ct-list.png", (668, 299, 160, 160), cx, cy, cs, cs, 14,
                op=Track([(0, 0), (2.45, 0), (2.5, 1, "hold"), (3.6, 1), (3.9, 0, "io")]),
                s=Track([(0, 1), (2.5, 1), (2.9, 1.08, "backout"), (3.5, 1.08), (3.8, 1, "io")]),
                ty=Track([(0, 0), (2.5, 0), (2.9, -6, "out"), (3.5, -6), (3.8, 0, "io")]),
                lift=Track([(0, 0), (2.5, 0), (2.9, 1, "out"), (3.5, 1), (3.8, 0, "io")]))
    P = (cx + cs / 2, cy + cs / 2); K = 2.4
    TX, TY = -K * (P[0] - 960), -K * (P[1] - 540)
    cam = dict(k=Track([(0, 1), (1.4, 1), (2.5, K, "io"), (3.6, K), (4.8, 1, "io")]),
               tx=Track([(0, 0), (1.4, 0), (2.5, TX, "io"), (3.6, TX), (4.8, 0, "io")]),
               ty=Track([(0, 0), (1.4, 0), (2.5, TY, "io"), (3.6, TY), (4.8, 0, "io")]))
    base = (P[0] + 10, P[1] + 10)
    back = card_point(bx, by, bw, 1440, 303, 51)
    cur = Cursor(base[0], base[1], 44,
                 tx=Track([(0, 640), (0.3, 640), (1.4, 0, "io"), (2.5, 960 - P[0], "io"), (3.4, 960 - P[0] + 4, "io"),
                           (4.8, 0, "io"), (6.3, back[0] - base[0] + 6, "io"), (6.9, back[0] - base[0] + 6), (8.4, 640, "io")]),
                 ty=Track([(0, 440), (0.3, 440), (1.4, 0, "io"), (2.5, 540 - P[1], "io"), (3.4, 540 - P[1] + 3, "io"),
                           (4.8, 0, "io"), (6.3, back[1] - base[1] + 6, "io"), (6.9, back[1] - base[1] + 6), (8.4, 440, "io")]),
                 click=Track([(0, 0), (3.2, 0), (3.6, 1, "out"), (3.61, 0, "hold"), (6.5, 0), (6.9, 1, "out"), (6.91, 0, "hold")]))
    return Scene("caretailor", "#FFF2C2", 9.4, [br, crop, cur], cam)

# 8 ── NurseTy: the gift flow plays inside the window (welcome → gift card → thank you), logo spins
@scene
def nursety():
    br = Browser(357, 156.7, 1299, Screens(["nt-welcome.png", "nt-gift.png", "nt-thanks.png"], mode="slide",
                                           idx=Track([(0, 0), (1.4, 0), (2.1, 1, "io"), (3.9, 1), (4.6, 2, "io"), (6.4, 2), (7.1, 3, "io")])))
    sk = [(0, 1)]
    for s0 in (1.4, 3.9, 6.4): sk += [(s0, 1), (s0 + .3, 1.06, "out"), (s0 + .7, 1, "spring")]
    tile = Tile(208, 637.6, 312, ["nt-logo.png"], 71, s=Track(sk), rot=Track([(0, 0), (7.3, 0), (8.7, -360, "io")]))
    return Scene("nursety", "#F1EBF5", 9.4, [br, tile])

# 9 ── Go Fredi: home page scrolls, slides to a provider profile, scrolls it, slides back home
@scene
def go_fredi():
    br = Browser(229, 163.2, 1462, Screens(["gf-home.png", "gf-profile.png"], mode="slide",
                                           idx=Track([(0, 0), (3.8, 0), (4.5, 1, "io"), (7.0, 1), (7.7, 2, "io")]),
                                           scroll={0: Track([(0, 0), (0.3, 0), (3.4, 2300, "io"), (4.6, 2300), (4.61, 0, "hold")]),
                                                   1: Track([(0, 0), (4.7, 0), (6.6, 1200, "io"), (7.8, 1200), (7.81, 0, "hold")])}))
    return Scene("go-fredi", "#FBEBD8", 9.2, [br])

# 10 ── Wanda Water: brand cover, dashboard → map → impact → dashboard, gentle float
@scene
def wanda_water():
    cover = ImageRect(-650, Y(0), 2157, 1078.6, "wd-cover.png", tx=Track([(0, 0), (4.5, -18, "sine"), (9, 0, "sine")]))
    br = Browser(975, 228.1, 1105, Screens(["wd-dash.png", "wd-map.png", "wd-impact.png"], mode="fade",
                                           idx=Track([(0, 0), (1.8, 0), (2.4, 1, "io"), (4.2, 1), (4.8, 2, "io"), (6.6, 2), (7.2, 3, "io")])),
                 ty=Track([(0, 0), (2.25, -14, "sine"), (4.5, 0, "sine"), (6.75, -14, "sine"), (9, 0, "sine")]))
    return Scene("wanda-water", "#0B2235", 9.0, [cover, br])

# 11 ── Eyre AI: cursor clicks "Join the meeting", the small window closes, camera pushes into the call
@scene
def eyre_ai():
    big = Browser(130, 182, 1299, Screens(["ey-call.png", "ey-setup.png"], idx=Track([(0, 0), (4.2, 0), (4.8, 1, "io"), (5.9, 1), (6.5, 2, "io")])),
                  zoom_max=1.2)
    small = Browser(1092, 487.9, 734, Screens(["ey-join.png"]), z=1,
                    s=Track([(0, 1), (1.9, 1), (2.5, .85, "in"), (7.0, .85), (7.8, 1, "spring")]),
                    op=Track([(0, 1), (2.0, 1), (2.5, 0, "in"), (7.0, 0), (7.6, 1, "out")]))
    bx, by = card_point(1092, 487.9, 734, 1440, 720, 658)
    cur = Cursor(bx + 4, by + 6, 44,
                 tx=Track([(0, 380), (0.3, 380), (1.4, 0, "io"), (2.2, 0), (3.2, 420, "io"), (3.21, 380, "hold")]),
                 ty=Track([(0, 260), (0.3, 260), (1.4, 0, "io"), (2.2, 0), (3.2, 300, "io"), (3.21, 260, "hold")]),
                 click=Track([(0, 0), (1.6, 0), (2.0, 1, "out"), (2.01, 0, "hold")]))
    K = 1.18; P = (130 + 1299 / 2, 182 + 1299 * 944 / 1440 / 2)
    cam = dict(k=Track([(0, 1), (2.2, 1), (3.4, K, "io"), (6.6, K), (7.6, 1, "io")]),
               tx=Track([(0, 0), (2.2, 0), (3.4, -K * (P[0] - 960), "io"), (6.6, -K * (P[0] - 960)), (7.6, 0, "io")]),
               ty=Track([(0, 0), (2.2, 0), (3.4, -K * (P[1] - 540), "io"), (6.6, -K * (P[1] - 540)), (7.6, 0, "io")]))
    return Scene("eyre-ai", "#ECEEF2", 8.8, [big, small, cur], cam)

# 12 ── Techni Zdalni: two dark screens swap views with a slide-up, light parallax float
@scene
def techni_zdalni():
    L = Browser(71.5, 377.6, 1013.6, Screens(["tz-course.png", "tz-exam.png"], mode="up", bg="#121218",
                                              idx=Track([(0, 0), (3.0, 0), (3.7, 1, "io"), (6.8, 1), (7.5, 2, "io")])),
                ty=Track([(0, 0), (4.5, -16, "sine"), (9, 0, "sine")]))
    R = Browser(929.1, 189.2, 1013.6, Screens(["tz-dash.png", "tz-cal.png"], mode="up", bg="#121218",
                                               idx=Track([(0, 0), (1.6, 0), (2.3, 1, "io"), (5.4, 1), (6.1, 2, "io")])),
                ty=Track([(0, 0), (4.5, 16, "sine"), (9, 0, "sine")]), z=1)
    return Scene("techni-zdalni", "#16122A", 9.0, [L, R])

# ── Mobile (portrait 996x1080 design, 664x720 out) variants ──────────────────
# Bankier Notowania: a taller browser (more of the page visible), same scroll + drop + zoom-out ending
@scene
def bankier_notowania_m():
    w = 920; k = w / 1440; vh = round((1080 - 2 * 59) / k - 44)
    D = 5712 - round(vh * 1600 / 1440)
    b = Browser(38, 59, w, Screens(["bankier-d.png"], scroll={0: Track([(0, 0), (6.0, D, "io"), (6.8, D), (6.81, 0, "hold")])}),
                zoom_max=2.0, vh=vh,
                ty=Track([(0, 0), (6.0, 0), (6.8, -1300, "in"), (6.81, 40, "hold"), (7.8, 0, "out")]),
                op=Track([(0, 1), (6.8, 1), (6.81, 0, "hold"), (7.8, 1, "out")]))
    K, TX, TY = 1.83, 16.0, 384.0
    cam = dict(k=Track([(0, 1), (6.8, 1), (6.81, K, "hold"), (8.8, K), (10.2, 1, "io")]),
               tx=Track([(0, 0), (6.8, 0), (6.81, TX, "hold"), (7.8, TX), (8.8, TX + 30, "linear"), (10.2, 0, "io")]),
               ty=Track([(0, 0), (6.8, 0), (6.81, TY, "hold"), (8.8, TY), (10.2, 0, "io")]))
    return Scene("bankier-notowania-m", "#EDF0F4", 10.2, [b], cam)
