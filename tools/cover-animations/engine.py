"""
Minimal motion engine for portfolio cover animations.
Design space: 1920x1080 (same as the Figma frames); output is scaled to OUT_W x OUT_H.
Every property is a Track of keyframes (t, value, easing-into-this-key), like Figma motion:
value holds before the first key and after the last one.
"""
import math, subprocess, os
import cairo
import numpy as np
from PIL import Image, ImageFilter

DESIGN_W, DESIGN_H = 1920, 1080
OUT_W, OUT_H = 1280, 720
FPS = 60
OS = OUT_W / DESIGN_W          # design -> output scale
SRC = os.path.join(os.path.dirname(__file__), "src")

# ---------------------------------------------------------------- easing
def _cubic_out(x): return 1 - (1 - x) ** 3
def _cubic_in(x): return x ** 3
def _cubic_io(x): return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def _back_out(x, s=1.4): x -= 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
EASE = {
    "linear": lambda x: x, "in": _cubic_in, "out": _cubic_out, "io": _cubic_io,
    "backout": _back_out, "spring": lambda x: _back_out(x, 1.0), "soft": lambda x: _back_out(x, .5),
    "sine": lambda x: .5 - .5 * math.cos(math.pi * x), "hold": None,
}

class Track:
    def __init__(self, keys):
        # keys: list of (t, value) or (t, value, ease)
        self.k = [(k[0], k[1], k[2] if len(k) > 2 else "io") for k in keys]
        self.k.sort(key=lambda k: k[0])
    def __call__(self, t):
        k = self.k
        if t <= k[0][0]: return k[0][1]
        if t >= k[-1][0]: return k[-1][1]
        for i in range(1, len(k)):
            if t < k[i][0]:
                t0, v0, _ = k[i - 1]; t1, v1, e = k[i]
                if e == "hold": return v0
                x = (t - t0) / (t1 - t0)
                return v0 + (v1 - v0) * EASE[e](x)
        return k[-1][1]

def T(v):
    """constant or Track"""
    return v if isinstance(v, Track) else Track([(0, v)])

# ---------------------------------------------------------------- images
_cache = {}
def load(name, width_out):
    """source image resized so that its width in OUTPUT pixels is width_out (capped at source)."""
    key = (name, int(width_out))
    if key in _cache: return _cache[key]
    im = Image.open(os.path.join(SRC, name)).convert("RGBA")
    w = min(im.width, int(round(width_out)))
    if w != im.width:
        im = im.resize((w, max(1, round(im.height * w / im.width))), Image.LANCZOS)
    surf = pil_to_surface(im)
    _cache[key] = (surf, im.width, im.height, Image.open(os.path.join(SRC, name)).size)
    return _cache[key]

def pil_to_surface(im):
    arr = np.asarray(im, dtype=np.uint8).copy()
    a = arr[..., 3:4].astype(np.uint16)
    rgb = (arr[..., :3].astype(np.uint16) * a // 255).astype(np.uint8)
    bgra = np.dstack([rgb[..., 2], rgb[..., 1], rgb[..., 0], arr[..., 3]])
    h, w = bgra.shape[:2]
    stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_ARGB32, w)
    buf = np.zeros((h, stride), dtype=np.uint8)
    buf[:, :w * 4] = bgra.reshape(h, w * 4)
    return cairo.ImageSurface.create_for_data(memoryview(buf), cairo.FORMAT_ARGB32, w, h, stride)

def shadow_surface(w, h, radius, layers):
    """soft drop shadow for a rounded rect of size w x h (output px). layers: [(dy, blur, alpha)]"""
    pad = int(max(b for _, b, _ in layers) * 2 + 4)
    W, H = int(w + pad * 2), int(h + pad * 2 + max(d for d, _, _ in layers))
    acc = np.zeros((H, W), dtype=np.float32)
    for dy, blur, alpha in layers:
        m = Image.new("L", (W, H), 0)
        from PIL import ImageDraw
        ImageDraw.Draw(m).rounded_rectangle([pad, pad + dy, pad + w, pad + dy + h], radius=radius, fill=255)
        m = m.filter(ImageFilter.GaussianBlur(blur / 2))
        acc += np.asarray(m, dtype=np.float32) / 255 * alpha
    acc = np.clip(acc, 0, 1)
    im = Image.fromarray(np.dstack([np.full((H, W), 10, np.uint8), np.full((H, W), 14, np.uint8),
                                    np.full((H, W), 25, np.uint8), (acc * 255).astype(np.uint8)]), "RGBA")
    return pil_to_surface(im), pad

def rrect(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()

def hexrgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))

# ---------------------------------------------------------------- scene objects
class Obj:
    """common transform tracks: tx, ty (design px), s (scale about centre), rot (deg), op (opacity)"""
    screen_space = False
    def __init__(self, tx=0, ty=0, s=1, rot=0, op=1, z=0):
        self.tx, self.ty, self.s, self.rot, self.op, self.z = T(tx), T(ty), T(s), T(rot), T(op), T(z)
    def box(self): raise NotImplementedError
    def apply(self, cr, t):
        x, y, w, h = self.box()
        cx, cy = x + w / 2, y + h / 2
        cr.translate(self.tx(t), self.ty(t))
        cr.translate(cx, cy); cr.rotate(math.radians(-self.rot(t))); sc = self.s(t); cr.scale(sc, sc); cr.translate(-cx, -cy)

class Screens:
    """screen content inside a device: list of image names, scroll per screen, transitions.
    idx: Track float — integer = shown screen, fraction = transition progress to next.
    mode: 'fade' | 'slide' (horizontal) | 'up' (new screen slides up)
    scroll: dict screen_index -> Track (source px from top)"""
    def __init__(self, names, idx=0, mode="fade", scroll=None, zoom=None, bg="#ffffff"):
        self.names = names; self.idx = T(idx); self.mode = mode; self.bg = hexrgb(bg)
        self.scroll = {k: T(v) for k, v in (scroll or {}).items()}
        self.zoom = T(zoom if zoom is not None else 1)
    def draw(self, cr, t, x, y, w, h, radius, res_w):
        cr.save(); rrect(cr, x, y, w, h, radius); cr.clip()
        cr.set_source_rgb(*self.bg); cr.paint()
        f = self.idx(t); i = int(math.floor(f)) % len(self.names); p = f - math.floor(f)
        j = (i + 1) % len(self.names)
        if p < 1e-4:
            self._one(cr, t, i, x, y, w, h, res_w, 0, 1)
        else:
            if self.mode == "fade":
                self._one(cr, t, i, x, y, w, h, res_w, 0, 1)
                self._one(cr, t, j, x, y, w, h, res_w, 0, p)
            elif self.mode == "slide":
                self._one(cr, t, i, x, y, w, h, res_w, -w * p, 1, )
                self._one(cr, t, j, x, y, w, h, res_w, w * (1 - p), 1)
            elif self.mode == "up":
                self._one(cr, t, i, x, y, w, h, res_w, 0, 1, dy=-h * .25 * p, dim=p * .35)
                self._one(cr, t, j, x, y, w, h, res_w, 0, 1, dy=h * (1 - p))
        cr.restore()
    def _one(self, cr, t, i, x, y, w, h, res_w, dx, alpha, dy=0, dim=0):
        name = self.names[i]
        surf, iw, ih, (sw, sh) = load(name, res_w)
        k = w / iw                                   # image px -> design px
        sc = self.scroll.get(i, T(0))(t) * (iw / sw) # source px -> image px
        z = self.zoom(t)
        cr.save()
        cr.rectangle(x + dx, y + dy, w, h); cr.clip()
        cr.translate(x + dx + w / 2, y + dy + h / 2); cr.scale(z, z); cr.translate(-w / 2, -h / 2)
        cr.scale(k, k)
        cr.set_source_surface(surf, 0, -sc)
        cr.get_source().set_filter(cairo.FILTER_GOOD)
        cr.paint_with_alpha(alpha)
        cr.restore()
        if dim > 0:
            cr.save(); cr.rectangle(x + dx, y + dy, w, h); cr.set_source_rgba(0, 0, 0, dim * .4); cr.fill(); cr.restore()

SHADOW = [(12, 32, .07), (2, 6, .03)]        # lighter shadow (reference: 1440 px wide browser)

class Browser(Obj):
    def __init__(self, x, y, w, screens, dark=False, zoom_max=1.0, vh=900, **kw):
        super().__init__(**kw); self.x, self.y, self.w = x, y, w; self.sc = screens; self.dark = dark
        self.vh = vh                                   # viewport height in 1440-wide css px (taller for portrait covers)
        self.k = w / 1440; self.h = (44 + vh) * self.k
        self.res_w = w * OS * zoom_max * 1.05
        sw, sh = int(w * OS), int(self.h * OS)
        f = self.k * OS
        self.shadow, self.pad = shadow_surface(sw, sh, 16 * f, [(d * f, b * f, a) for d, b, a in SHADOW])
    def box(self): return self.x, self.y, self.w, self.h
    def draw(self, cr, t):
        x, y, w, k = self.x, self.y, self.w, self.k
        cr.save(); self.apply(cr, t)
        op = self.op(t)
        cr.push_group()
        # shadow (drawn in output px space)
        cr.save(); cr.translate(x, y); cr.scale(1 / OS, 1 / OS)
        cr.set_source_surface(self.shadow, -self.pad, -self.pad); cr.paint(); cr.restore()
        rrect(cr, x, y, w, self.h, 16 * k); cr.save(); cr.clip()
        bar = (.13, .13, .15) if self.dark else (.965, .965, .97)
        cr.set_source_rgb(*bar); cr.paint()
        dot = (.32, .32, .35) if self.dark else (.82, .82, .84)
        for i in range(3):
            cr.arc(x + (26 + i * 20) * k, y + 22 * k, 6 * k, 0, 2 * math.pi); cr.set_source_rgb(*dot); cr.fill()
        rrect(cr, x + 540 * k, y + 12 * k, 360 * k, 20 * k, 10 * k)
        cr.set_source_rgb(*((.2, .2, .23) if self.dark else (.91, .91, .925))); cr.fill()
        self.sc.draw(cr, t, x, y + 44 * k, w, self.vh * k, 0, self.res_w)
        cr.restore()
        rrect(cr, x + .5, y + .5, w - 1, self.h - 1, 16 * k)
        cr.set_source_rgba(0, 0, 0, .08 if not self.dark else .25); cr.set_line_width(1.6 * k); cr.stroke()
        cr.pop_group_to_source(); cr.paint_with_alpha(op)
        cr.restore()

class Phone(Obj):
    def __init__(self, x, y, w, screens, short=False, zoom_max=1.0, **kw):
        super().__init__(**kw); self.x, self.y, self.w = x, y, w; self.sc = screens
        self.k = w / 399; self.sh = 667 if short else 812; self.h = (self.sh + 24) * self.k; self.short = short
        self.res_w = 375 * self.k * OS * zoom_max * 1.05
        f = self.k * OS
        self.shadow, self.pad = shadow_surface(int(w * OS), int(self.h * OS), 58 * f,
                                               [(24 * f / 2, 60 * f / 2, .09), (4 * f / 2, 12 * f / 2, .04)])
    def box(self): return self.x, self.y, self.w, self.h
    def draw(self, cr, t):
        x, y, w, k = self.x, self.y, self.w, self.k
        cr.save(); self.apply(cr, t); op = self.op(t)
        cr.push_group()
        cr.save(); cr.translate(x, y); cr.scale(1 / OS, 1 / OS)
        cr.set_source_surface(self.shadow, -self.pad, -self.pad); cr.paint(); cr.restore()
        rrect(cr, x, y, w, self.h, 58 * k); cr.set_source_rgb(.07, .07, .08); cr.fill()
        self.sc.draw(cr, t, x + 12 * k, y + 12 * k, 375 * k, self.sh * k, 46 * k, self.res_w)
        if not self.short:
            rrect(cr, x + (399 - 110) / 2 * k, y + 24 * k, 110 * k, 32 * k, 16 * k); cr.set_source_rgb(.07, .07, .08); cr.fill()
        cr.pop_group_to_source(); cr.paint_with_alpha(op)
        cr.restore()

class Tile(Obj):
    """rounded image tile (logo); names: list for crossfade via idx"""
    def __init__(self, x, y, size, names, radius, idx=0, inset=0.0, **kw):
        super().__init__(**kw); self.x, self.y, self.size = x, y, size; self.r = radius
        self.sc = Screens(names, idx=idx, mode="fade"); self.inset = inset
        f = OS
        self.shadow, self.pad = shadow_surface(int(size * OS), int(size * OS), radius * OS,
                                               [(12 * f, 32 * f, .10), (2 * f, 6 * f, .04)])
    def box(self): return self.x, self.y, self.size, self.size
    def draw(self, cr, t):
        cr.save(); self.apply(cr, t); op = self.op(t); cr.push_group()
        cr.save(); cr.translate(self.x, self.y); cr.scale(1 / OS, 1 / OS)
        cr.set_source_surface(self.shadow, -self.pad, -self.pad); cr.paint(); cr.restore()
        # crop the source's own outer corners (inset) so only the tile's interior shows
        cr.save(); rrect(cr, self.x, self.y, self.size, self.size, self.r); cr.clip()
        ins = self.inset * self.size
        cr.translate(self.x - ins, self.y - ins)
        s2 = self.size + 2 * ins
        self.sc.draw(cr, t, 0, 0, s2, s2, 0, s2 * OS * 1.2)
        cr.restore()
        cr.pop_group_to_source(); cr.paint_with_alpha(op); cr.restore()

class ImageRect(Obj):
    def __init__(self, x, y, w, h, name, **kw):
        super().__init__(**kw); self.x, self.y, self.w, self.h = x, y, w, h; self.name = name
    def box(self): return self.x, self.y, self.w, self.h
    def draw(self, cr, t):
        cr.save(); self.apply(cr, t)
        surf, iw, ih, _ = load(self.name, self.w * OS * 1.3)
        cr.rectangle(self.x, self.y, self.w, self.h); cr.clip()
        sc = max(self.w / iw, self.h / ih)
        cr.translate(self.x + (self.w - iw * sc) / 2, self.y + (self.h - ih * sc) / 2); cr.scale(sc, sc)
        cr.set_source_surface(surf, 0, 0); cr.get_source().set_filter(cairo.FILTER_GOOD); cr.paint_with_alpha(self.op(t))
        cr.restore()

class Crop(Obj):
    """a rectangle cut out of a device screen image (for 'hover lift' of a single UI card).
    src_box: (x, y, w, h) in source px; placed at design box (x, y, w, h)."""
    def __init__(self, name, src_box, x, y, w, h, radius, lift=None, **kw):
        super().__init__(**kw); self.name, self.sb = name, src_box; self.x, self.y, self.w, self.h = x, y, w, h
        self.r = radius; self.lift = T(lift if lift is not None else 0)
        self.shadow, self.pad = shadow_surface(int(w * OS), int(h * OS), radius * OS, [(14 * OS, 34 * OS, .22)])
    def box(self): return self.x, self.y, self.w, self.h
    def draw(self, cr, t):
        cr.save(); self.apply(cr, t); op = self.op(t); L = self.lift(t)
        if op <= 0: cr.restore(); return
        cr.push_group()
        if L > 0:
            cr.save(); cr.translate(self.x, self.y); cr.scale(1 / OS, 1 / OS)
            cr.set_source_surface(self.shadow, -self.pad, -self.pad); cr.paint_with_alpha(L); cr.restore()
        surf, iw, ih, (sw, sh) = load(self.name, 3000)
        f = iw / sw
        rrect(cr, self.x, self.y, self.w, self.h, self.r); cr.clip()
        sx, sy, sbw, sbh = self.sb
        cr.translate(self.x, self.y); cr.scale(self.w / (sbw * f), self.h / (sbh * f))
        cr.set_source_surface(surf, -sx * f, -sy * f); cr.get_source().set_filter(cairo.FILTER_GOOD); cr.paint()
        cr.pop_group_to_source(); cr.paint_with_alpha(op); cr.restore()

class Cursor(Obj):
    screen_space = True
    def __init__(self, x, y, size=44, click=None, **kw):
        super().__init__(**kw); self.x, self.y, self.size = x, y, size; self.click = T(click if click is not None else 0)
    def box(self): return self.x, self.y, self.size, self.size
    def draw(self, cr, t):
        op = self.op(t)
        if op <= 0: return
        cr.save()
        cr.translate(self.x + self.tx(t), self.y + self.ty(t))
        c = self.click(t)
        if c > 0:   # click ripple
            cr.arc(0, 0, 18 + 30 * c, 0, 2 * math.pi); cr.set_source_rgba(0, 0, 0, .18 * (1 - c)); cr.fill()
        s = self.size / 24 * ((1 - .15 * math.sin(math.pi * min(1, c * 2))) if c > 0 else 1)
        cr.scale(s, s); cr.translate(-4, -2.5)
        pts = [(4, 2.5), (4, 19), (8.6, 14.8), (11.6, 21.4), (14.4, 20.2), (11.5, 13.7), (17.8, 13.7)]
        cr.move_to(*pts[0]); [cr.line_to(*p) for p in pts[1:]]; cr.close_path()
        cr.set_source_rgba(.07, .07, .07, op); cr.fill_preserve()
        cr.set_source_rgba(1, 1, 1, op); cr.set_line_width(1.4); cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.stroke()
        cr.restore()

# ---------------------------------------------------------------- scene / render
class Scene:
    def __init__(self, name, bg, duration, objects, cam=None):
        self.name, self.bg, self.dur, self.objs = name, hexrgb(bg), duration, objects
        cam = cam or {}
        self.ck, self.ctx, self.cty = T(cam.get("k", 1)), T(cam.get("tx", 0)), T(cam.get("ty", 0))
    def frame(self, t):
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, OUT_W, OUT_H)
        cr = cairo.Context(surf)
        cr.set_source_rgb(*self.bg); cr.paint()
        cr.scale(OS, OS)
        cr.save()
        k = self.ck(t); cx, cy = DESIGN_W / 2, DESIGN_H / 2
        cr.translate(cx + self.ctx(t), cy + self.cty(t)); cr.scale(k, k); cr.translate(-cx, -cy)
        world = [o for o in self.objs if not o.screen_space]
        world.sort(key=lambda o: o.z(t))
        for o in world: o.draw(cr, t)
        cr.restore()
        for o in self.objs:
            if o.screen_space: o.draw(cr, t)
        surf.flush()
        return surf
    def render(self, path, frames=None):
        n = int(round(self.dur * FPS))
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{OUT_W}x{OUT_H}",
               "-r", str(FPS), "-i", "-", "-c:v", "ffv1", "-level", "3", "-pix_fmt", "yuv420p", path]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for i in (frames or range(n)):
            s = self.frame(i / FPS)
            p.stdin.write(bytes(s.get_data()))
        p.stdin.close(); p.wait()
        return n
    def still(self, t, path):
        self.frame(t).write_to_png(path)

class Wheel(Obj):
    """Carousel of screen cards on an arc (Figma 'Anim · Bankier Smart').
    slots: list of (cx, cy, rot) for slot index -3..3 (rot in Figma degrees, CCW positive).
    names: images assigned to base slots -3..3. step: Track 0..N, how many slots the wheel moved left.
    dim: max darkening of off-centre cards."""
    def __init__(self, slots, names, w, h, radius, step, dim=.42):
        super().__init__(); self.slots = slots; self.names = names; self.w, self.h, self.r = w, h, radius
        self.step = T(step); self.dim = dim
        n = len(slots); self.half = n // 2
        # extrapolated end points for smooth spline
        a, b = slots[0], slots[1]; c, d = slots[-2], slots[-1]
        self.pts = [tuple(2 * a[i] - b[i] for i in range(3))] + list(slots) + [tuple(2 * d[i] - c[i] for i in range(3))]
    def box(self): return 0, 0, 1, 1
    def at(self, p):
        """Catmull-Rom interpolation of (cx, cy, rot) at continuous slot p in [-half-1, half+1]"""
        P = self.pts; o = self.half + 1          # index of slot 0 in pts
        f = p + o; i = int(math.floor(f)); u = f - i
        i = max(1, min(len(P) - 3, i))
        if f < 1 or f > len(P) - 2:               # linear outside
            i = 0 if f < 1 else len(P) - 2; u = f - i
            return tuple(P[i][k] + (P[i + 1][k] - P[i][k]) * u for k in range(3))
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        return tuple(.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * u + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * u * u
                           + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * u ** 3) for k in range(3))
    def draw(self, cr, t):
        st = self.step(t); n = len(self.names); half = n / 2
        items = []
        for i, name in enumerate(self.names):
            p = (i - self.half) - st
            p = ((p + half) % n) - half              # wrap into [-n/2, n/2)
            items.append((abs(p), p, name))
        items.sort(key=lambda x: -x[0])               # far cards first, centre on top
        for ap, p, name in items:
            cx, cy, rot = self.at(p)
            surf, iw, ih, _ = load(name, self.w * OS * 1.05)
            cr.save()
            cr.translate(cx, cy); cr.rotate(math.radians(-rot)); cr.translate(-self.w / 2, -self.h / 2)
            rrect(cr, 0, 0, self.w, self.h, self.r); cr.clip()
            cr.save(); cr.scale(self.w / iw, self.h / ih); cr.set_source_surface(surf, 0, 0)
            cr.get_source().set_filter(cairo.FILTER_GOOD); cr.paint(); cr.restore()
            d = min(1.0, ap) * self.dim
            if d > 0: cr.set_source_rgba(0, 0, 0, d); cr.paint()
            cr.restore()

class Rect(Obj):
    def __init__(self, x, y, w, h, color, radius=0, **kw):
        super().__init__(**kw); self.x, self.y, self.w, self.h, self.c, self.r = x, y, w, h, hexrgb(color), radius
    def box(self): return self.x, self.y, self.w, self.h
    def draw(self, cr, t):
        rrect(cr, self.x, self.y, self.w, self.h, self.r) if self.r else cr.rectangle(self.x, self.y, self.w, self.h)
        cr.set_source_rgb(*self.c); cr.fill()

class ClipGroup(Obj):
    """draws children clipped to a rectangle"""
    def __init__(self, x, y, w, h, children, **kw):
        super().__init__(**kw); self.x, self.y, self.w, self.h, self.ch = x, y, w, h, children
    def box(self): return self.x, self.y, self.w, self.h
    def draw(self, cr, t):
        cr.save(); cr.rectangle(self.x, self.y, self.w, self.h); cr.clip()
        for c in self.ch: c.draw(cr, t)
        cr.restore()
