"""TUTAY cover: lime cover -> zoom into the black logo until the frame is black -> mobile page slides in and scrolls
to the footer -> zoom on the footer logo while the background turns lime -> back on the cover (seamless loop).
Usage: python3 tutay_cover.py [still T out.png]"""
import cairo, math, re, subprocess, sys

SRC = "src/tu/"
W, H, OW, OH, FPS = 1920, 1080, 1280, 720, 60
OS = OW / W
LIME = (0xDB / 255, 0xFE / 255, 0x01 / 255)
FOOT_BG = (241 / 255, 242 / 255, 244 / 255)
D = re.search(r'<path d="([^"]+)"', open(SRC + "cover.svg").read()).group(1)
PAGE = cairo.ImageSurface.create_from_png(SRC + "page.png")       # 440 x 4525 (mobile, from the PDF)
PW, PH = 440, 4525
PS = 674 / PW                                                       # page scale on screen (2.svg / 3.svg)
PX = 623
Y_START, Y_END = 117, -5856                                         # page top on screen: 2.svg / 3.svg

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

def clamp(x): return min(max(x, 0.0), 1.0)
def io(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def ioq(x): x = clamp(x); return 2 * x * x if x < .5 else 1 - (-2 * x + 2) ** 2 / 2
def seg(t, a, b, e=io): return e((t - a) / (b - a))
lerp = lambda a, b, k: a + (b - a) * k

# ---------- timeline ----------
ZIN = (0.5, 1.75); ZIN_PT = (647.0, 520.0); ZIN_MAX = 70.0    # zoom into the 't' stem until all black
RISE = (1.75, 2.65)                                              # page slides up into place (2.svg)
SCROLL = (2.95, 8.0)                                             # smooth ease in/out to the footer (3.svg)
ZOUT = (8.35, 10.15)                                             # zoom on the footer logo -> cover
LIME_IN = (9.2, 9.95)                                          # starts once the zoomed footer fills the frame
SWAP = (8.4, 8.7)                                                # raster footer logo -> vector logo
T = 10.75

# logo frames: cover logo bbox (597,397)-(1322,685); footer logo in the page (190,4352)-(249,4375)
COV = (597.0, 397.0, 725.0)                                      # x, y, width
FOOT_PAGE = (190.0, 4352.0, 59.0)
def foot_on_screen():
    return (PX + FOOT_PAGE[0] * PS, Y_END + FOOT_PAGE[1] * PS, FOOT_PAGE[2] * PS)

def page_top(t):
    if t < RISE[1]: return lerp(H + 40, Y_START, seg(t, *RISE))
    return lerp(Y_START, Y_END, seg(t, *SCROLL))

def draw_page(cr, top, alpha=1.0):
    cr.save(); cr.rectangle(PX, top, PW * PS, PH * PS); cr.clip()
    cr.translate(PX, top); cr.scale(PS, PS)
    p = cairo.SurfacePattern(PAGE); p.set_filter(cairo.FILTER_GOOD); cr.set_source(p); cr.paint_with_alpha(alpha)
    cr.restore()

def draw_logo(cr, alpha=1.0):
    path(cr, D); cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); cr.set_source_rgba(0, 0, 0, alpha); cr.fill()

def frame_at(t):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, OW, OH); cr = cairo.Context(surf); cr.scale(OS, OS)
    if t < ZIN[1]:
        # 1. cover, zoom into the logo stem (exponential zoom)
        k = seg(t, *ZIN, ioq); z = ZIN_MAX ** k
        cr.set_source_rgb(*LIME); cr.paint()
        cx, cy = ZIN_PT
        tx = lerp(cx, W / 2, k); ty = lerp(cy, H / 2, k)
        cr.translate(tx, ty); cr.scale(z, z); cr.translate(-cx, -cy)
        draw_logo(cr)
    elif t < ZOUT[0]:
        # 2-3. black, page rises and scrolls to the footer
        cr.set_source_rgb(0, 0, 0); cr.paint()
        draw_page(cr, page_top(t))
    else:
        # 4. zoom on the footer logo, background turns lime, ends on the cover
        k = seg(t, *ZOUT)
        fx, fy, fw = foot_on_screen(); cxl, cyl, cw = COV
        s = (fw / cw) * ((cw / fw) ** k)                             # logo scale relative to the cover logo
        lx = lerp(fx, cxl, k); ly = lerp(fy, cyl, k)                  # logo top-left on screen
        cam = s * cw / fw                                             # camera scale applied to the page
        A = (lx - fx * cam, ly - fy * cam)                            # camera translation (keeps the logo anchored)
        cr.set_source_rgb(0, 0, 0); cr.paint()
        cr.save(); cr.translate(*A); cr.scale(cam, cam); draw_page(cr, Y_END); cr.restore()
        li = seg(t, *LIME_IN)
        if li > 0:
            # footer grey -> lime, whole frame
            g = min(1, li * 1.6)
            cr.set_source_rgba(*[lerp(FOOT_BG[i], LIME[i], li) for i in range(3)], g); cr.paint()
        # vector logo on top of the footer logo
        sw = seg(t, *SWAP)
        if sw > 0:
            cr.save()
            if li <= 0:   # cover the raster logo with the footer grey first
                cr.set_source_rgba(*FOOT_BG, sw)
                cr.rectangle(lx - 6 * s, ly - 6 * s, (cw + 12) * s, 300 * s); cr.fill()
            cr.translate(lx, ly); cr.scale(s, s); cr.translate(-cxl, -cyl); draw_logo(cr, sw); cr.restore()
    surf.flush(); return surf

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "still":
        frame_at(float(sys.argv[2])).write_to_png(sys.argv[3]); sys.exit()
    slug = "tutay"; n = int(round(T * FPS))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{OW}x{OH}", "-r", str(FPS),
           "-i", "-", "-c:v", "ffv1", "-level", "3", "-pix_fmt", "bgr0", f"master/{slug}.mkv"]   # RGB master: one colour conversion at encode time
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        sf = frame_at(i / FPS); pr.stdin.write(bytes(sf.get_data()))
        if i == 0: sf.write_to_png(f"master/{slug}.png")
    pr.stdin.close(); pr.wait(); print("frames", n, "T", T)
