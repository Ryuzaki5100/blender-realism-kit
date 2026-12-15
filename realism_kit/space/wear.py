"""space.wear: wear with a cause, as alpha decals a game engine can show.

A plan with a ``wear`` block gets decal quads (one alpha PNG per shape, a few materials) laid on
floors and walls. Every mark is made by a rule that names its physical cause; the causes and the
number of marks are written to ``scene.info["wear"]`` so the element's notes can quote them.

Rules (all switchable by setting their strength to 0):

* ``lanes``     a traffic lane as wide as the comb (1.0 m), 15 to 20 percent darker for 1.5 m from each comb
                plate, then fading to nothing over the next 2 m; crushed pile (the lane is a little glossier).
* ``grime``     dark band across each comb plate end (rubber and grit from the comb teeth).
* ``blotches``  1 to 3 m soil patches along the walking lines between the escalator exits of a storey.
* ``damp``      a darker, slightly glossier strip at the foot of perimeter walls (capillary rise) and a
                square patch around some column bases (condensation running down the shaft), plus the
                matching tide mark up the wall face: a wavy line 2 to 5 mm wide with a darker band below it.
* ``scuffs``    clusters of crisp rubber and trolley streaks (5 to 30 mm tall, 50 to 400 mm long, 0.05 to
                0.35 m above the floor, edge blur at most 3 mm, tapered ends so no rectangle shows), put
                where traffic turns: wall corners, door jambs, column arrises, beside the escalator combs.
* ``guardBase`` kicked grit along the foot of every glass guard (floor strip on the slab side).

Stains are yellow-brown (hue 40 to 60 degrees) or neutral grey, never red-brown. Floor stains are
darker copies of the graded carpet (``wear.tints`` overrides the defaults). Textures are generated from
a seed (numpy), so a build is reproducible. Marks sit about 6 mm proud of their surface in the model
(a decal in the engine).
"""

import math
import os

import bpy
import numpy as np

from .. import units
from . import plan as P

TINTS = {  # linear RGB
    "soil": (0.090, 0.070, 0.030),
    "damp": (0.070, 0.060, 0.025),
    "scuff": (0.050, 0.045, 0.035),
    "grime": (0.040, 0.037, 0.030),
    "lane": (0.090, 0.070, 0.030),
    "tide": (0.040, 0.036, 0.016),
}
ROUGH = {"soil": 0.95, "damp": 0.8, "scuff": 0.7, "grime": 0.85, "lane": 0.6, "tide": 0.8}  # lane: crushed pile is glossier
# measured limits of the streak textures (metres); the textures draw inside them and a test checks them
SCUFF = {"thicknessM": (0.005, 0.030), "lengthM": (0.05, 0.40), "blurM": 0.003, "heightM": (0.05, 0.35)}
TIDE = {"widthM": (0.002, 0.005)}
TIDE_BASE = (0.24, 0.33, 0.42)  # metres above the floor of the three tide variants (0.2-0.5 m)
PXM = {"scuff": 1280.0, "tide": 1024.0}  # texture pixels per metre of the scuff and tide textures
DEFAULT = {
    "seed": 11,
    "dir": "work/wear",
    "lanes": {"strength": 0.40, "plateauM": 1.5, "lengthM": 3.5, "widthM": 1.0},
    "grime": {"strength": 0.35, "depthM": 0.4},
    "blotches": {"strength": 0.15, "sizeM": [1.0, 3.0], "spacingM": 4.0, "max": 40},
    "damp": {"strength": 0.38, "widthM": 0.6, "lengthM": [2.0, 4.0], "perWallM": 16.0, "columnShare": 0.4, "tideM": 0.5},
    "scuffs": {"strength": 0.55, "clusterM": 1.6, "heightM": 0.3, "cornerShare": 0.95, "jambShare": 0.85, "columnShare": 0.9,
               "combShare": 0.95, "midWallPerM": 7.0},
    "guardBase": {"strength": 0.18, "widthM": 0.25},
}


def hue_deg(rgb):
    r, g, b = rgb
    mx, mn = max(rgb), min(rgb)
    if mx - mn < 1e-9:
        return None
    if mx == r:
        h = 60.0 * (((g - b) / (mx - mn)) % 6)
    elif mx == g:
        h = 60.0 * ((b - r) / (mx - mn) + 2)
    else:
        h = 60.0 * ((r - g) / (mx - mn) + 4)
    return h


def fix_hue(rgb):
    """Nudge a tint with a hue under 40 degrees to 41 so it never reads red-brown (keeps its value)."""
    h = hue_deg(rgb)
    mx, mn = max(rgb), min(rgb)
    sat = 0.0 if mx <= 0 else (mx - mn) / mx
    if h is None or sat < 0.25 or h >= 40.0:
        return rgb
    r, b = rgb[0], rgb[2]
    g = b + (r - b) * 41.0 / 60.0  # hue = 60 * (g - b) / (r - b)
    return (r, g, b)


def tint_ok(rgb):
    """Yellow-brown (hue 40 to 60) or neutral (saturation under 0.25): never red-brown."""
    mx, mn = max(rgb), min(rgb)
    sat = 0.0 if mx <= 0 else (mx - mn) / mx
    if sat < 0.25:
        return True
    h = hue_deg(rgb)
    return h is not None and 39.99 <= h <= 60.01


def _smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _fbm(rs, h, w, cells=(4, 4), octaves=4):
    out = np.zeros((h, w))
    amp, tot = 1.0, 0.0
    cy, cx = cells
    for _ in range(octaves):
        g = rs.rand(cy + 1, cx + 1)
        ys = np.linspace(0, cy, h)
        xs = np.linspace(0, cx, w)
        y0 = np.minimum(ys.astype(int), cy - 1)
        x0 = np.minimum(xs.astype(int), cx - 1)
        fy = (ys - y0)[:, None]
        fx = (xs - x0)[None, :]
        a = g[y0][:, x0] * (1 - fx) + g[y0][:, x0 + 1] * fx
        b = g[y0 + 1][:, x0] * (1 - fx) + g[y0 + 1][:, x0 + 1] * fx
        out += amp * (a * (1 - fy) + b * fy)
        tot += amp
        amp *= 0.5
        cy, cx = cy * 2, cx * 2
    return out / tot


def _lane_alpha(rs, n=512, lane_len=3.5, plateau=1.5, width=1.0, quad_w=1.3):
    """Traffic lane: full strength for ``plateau`` m from the comb, fading to 0 at ``lane_len``; the edge sits at
    ``width`` across with a rough 6 cm fringe; directional streaks along u (the pile is crushed one way)."""
    u = np.linspace(0, 1, n)[None, :]
    v = np.linspace(-1, 1, n)[:, None] * quad_w / 2  # metres across
    streak = _fbm(rs, n, n, (2, 28), 3)  # elongated along u
    fringe = _fbm(rs, n, n, (6, 6), 3)
    edge = 1.0 - _smooth(np.abs(v) + 0.05 * (fringe - 0.5) * 2, width / 2 - 0.04, width / 2 + 0.05)
    along = 1.0 - _smooth(u * lane_len, plateau, lane_len)
    return np.clip(edge * along * (0.82 + 0.36 * streak), 0, 1)


def _blur(a, k):
    """Separable box blur (k px) for soft fields."""
    if k <= 1:
        return a
    ker = np.ones(k) / k
    a = np.apply_along_axis(lambda r: np.convolve(r, ker, mode="same"), 1, a)
    return np.apply_along_axis(lambda r: np.convolve(r, ker, mode="same"), 0, a)


def _scuff_alpha(rs, w=2048, h=384):
    """A 1.6 x 0.3 m cluster of rubber and trolley streaks. 1 px = 0.78 mm. Each streak is 5-30 mm thick,
    50-400 mm long, slightly curved and tilted, with a 3 mm edge ramp and tapered ends; clusters are a few
    streaks bunched together. The outer 8 px are always empty, so no rectangle shows."""
    px = PXM["scuff"] / 1000.0  # px per mm
    out = np.zeros((h, w))
    yy = np.arange(h)[:, None].astype(float)
    xx = np.arange(w)[None, :].astype(float)
    blur_px = SCUFF["blurM"] * 1000 * px
    ncl = int(rs.randint(3, 5))
    for _ in range(ncl):
        cx = rs.uniform(0.15, 0.85) * w
        cy = rs.uniform(0.25, 0.75) * h
        for _s in range(int(rs.randint(6, 11))):
            L = rs.uniform(SCUFF["lengthM"][0], SCUFF["lengthM"][1]) * 1000 * px
            th = rs.uniform(SCUFF["thicknessM"][0], SCUFF["thicknessM"][1]) * 1000 * px
            x0 = np.clip(cx + rs.normal(0, 0.09 * w), 0.5 * L + 12, w - 0.5 * L - 12)
            y0 = np.clip(cy + rs.normal(0, 0.12 * h), th + 14, h - th - 14)
            ang = math.radians(rs.uniform(-7, 7))
            bend = rs.uniform(-1.5, 1.5) * th
            xl, xh = int(max(x0 - L / 2 - 4, 0)), int(min(x0 + L / 2 + 4, w))
            yl, yh = int(max(y0 - L * 0.2 - th * 3, 0)), int(min(y0 + L * 0.2 + th * 3, h))
            X = xx[:, xl:xh]
            Y = yy[yl:yh, :]
            u = (X - x0) / (L / 2)  # -1..1 along the streak
            yc = y0 + math.tan(ang) * (X - x0) + bend * u * u
            d = np.abs(Y - yc)
            core = np.clip((th / 2 - d) / max(blur_px, 1.0) + 0.5, 0, 1)
            taper = np.clip((1.0 - np.abs(u)) / 0.25, 0, 1) ** 0.7
            grain = 0.55 + 0.45 * rs.rand(1, xh - xl) ** 0.5 * (0.7 + 0.3 * rs.rand(yh - yl, xh - xl))
            a = core * taper * grain * rs.uniform(0.7, 1.0)
            out[yl:yh, xl:xh] = np.maximum(out[yl:yh, xl:xh], a)
    out[:8, :] = out[-8:, :] = 0.0
    out[:, :8] = out[:, -8:] = 0.0
    return np.clip(out, 0, 1)


def _tide_alpha(rs, base_m, w=4096, h=512):
    """Tide mark on a 4.0 x 0.5 m wall panel (1 px = about 1 mm): a wavy crisp line 2-5 mm wide at ``base_m``
    above the floor, a darker blotchy band below it (damp pulls the paper dark toward the floor) and clear
    paper above."""
    px = PXM["tide"] / 1000.0
    x = np.arange(w).astype(float)
    wave = (_fbm(rs, 1, w, (1, 14), 4)[0] - 0.5) * 2 * 0.022 * 1000 * px  # about +-22 mm
    ripple = (_fbm(rs, 1, w, (1, 90), 2)[0] - 0.5) * 2 * 0.004 * 1000 * px
    hy = base_m * 1000 * px + wave + ripple
    wid = (TIDE["widthM"][0] + (TIDE["widthM"][1] - TIDE["widthM"][0]) * _fbm(rs, 1, w, (1, 20), 2)[0]) * 1000 * px
    Y = np.arange(h)[:, None].astype(float)
    d = np.abs(Y - hy[None, :])
    line = np.clip((wid[None, :] / 2 - d) / 1.2 + 0.5, 0, 1) * (0.55 + 0.35 * _fbm(rs, h, w, (4, 40), 2))
    below = (Y < hy[None, :] - wid[None, :] / 2).astype(float)
    depth = np.clip((hy[None, :] - Y) / max(hy.mean(), 1), 0, 1)
    blot = _fbm(rs, h, w, (3, 16), 4)
    band = below * (0.10 + 0.18 * depth) * (0.5 + 0.9 * blot)
    out = np.maximum(line, band)
    xs = np.arange(w)[None, :].astype(float)
    taper = _smooth(xs, 6, 0.30 * PXM["tide"]) * (1.0 - _smooth(xs, w - 0.30 * PXM["tide"], w - 6))  # 0.3 m ramps, no hard end
    out = out * taper
    out[:4, :] = out[-4:, :] = 0.0
    out[:, :6] = out[:, -6:] = 0.0
    return np.clip(out, 0, 1)


def shape_alpha(kind, rs, n=256):
    """Alpha mask 0..1. u runs along x, v along y. ``kind``: lane, blob, strip, scuff, tide0..tide2."""
    if kind == "lane":
        return _lane_alpha(rs, n)
    if kind == "blob":
        x = np.linspace(-1, 1, n)[None, :]
        y = np.linspace(-1, 1, n)[:, None]
        nz = _fbm(rs, n, n, (3, 3))
        r = np.sqrt(x * x + y * y) * (1.0 + 0.6 * (nz - 0.5))
        return np.clip((1.0 - _smooth(r, 0.35, 0.95)) * (0.65 + 0.7 * _fbm(rs, n, n, (6, 6))), 0, 1)
    if kind == "strip":
        h, w = n // 4, n
        v = np.linspace(-1, 1, h)[:, None]
        u = np.linspace(0, 1, w)[None, :]
        streak = _fbm(rs, h, w, (6, 24), 3)
        edge = 1.0 - _smooth(np.abs(v) + 0.35 * (streak - 0.5), 0.35, 1.0)
        ends = _smooth(u, 0.0, 0.12) * (1.0 - _smooth(u, 0.88, 1.0))
        return np.clip(edge * ends * (0.55 + 0.9 * streak), 0, 1)
    if kind == "scuff":
        return _scuff_alpha(rs)
    if kind.startswith("tide"):
        return _tide_alpha(rs, TIDE_BASE[int(kind[4:])])
    raise ValueError(kind)


def _image(name, alpha, path):
    h, w = alpha.shape
    img = bpy.data.images.new(name, w, h, alpha=True)
    px = np.ones((h, w, 4), dtype=np.float32)
    px[..., 3] = alpha
    img.pixels.foreach_set(px.ravel())
    img.alpha_mode = "STRAIGHT"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    return img


def _material(name, tint, rough, img):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*tint, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.1  # a stain adds no gloss of its own
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "EXTEND"
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "strength"
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(tex.outputs["Alpha"], mul.inputs[0])
    nt.links.new(attr.outputs["Alpha"], mul.inputs[1])
    nt.links.new(mul.outputs["Value"], b.inputs["Alpha"])
    return mat


class _Decals:
    def __init__(self, sc, cfg):
        self.sc, self.cfg = sc, cfg
        self.rs = np.random.RandomState(int(cfg["seed"]))
        self.dir = cfg["dir"] if os.path.isabs(cfg["dir"]) else os.path.join(sc.base_dir, cfg["dir"])
        self.tints = dict(TINTS)
        for k, v in (cfg.get("tints") or {}).items():
            self.tints[k] = fix_hue(tuple(v))
        self.imgs = {}
        self.mats = {}
        self.quads = {}  # material key -> list of (corners, strength, uv u range)
        self.marks = []

    def img(self, shape):
        if shape not in self.imgs:
            size = {"lane": 512, "blob": 512, "strip": 1024}.get(shape, 0)
            order = ("lane", "blob", "strip", "scuff", "tide0", "tide1", "tide2")
            rs = np.random.RandomState(int(self.cfg["seed"]) + order.index(shape))
            self.imgs[shape] = _image("wear_" + shape, shape_alpha(shape, rs, size), os.path.join(self.dir, shape + ".png"))
        return self.imgs[shape]

    def mat(self, shape, cls):
        key = (shape, cls)
        if key not in self.mats:
            self.mats[key] = _material("wear_%s_%s" % (shape, cls), self.tints[cls], ROUGH[cls], self.img(shape))
        return key

    def quad(self, shape, cls, c, u, v, length, width, strength, cause, urange=(0.0, 1.0)):
        """Quad centred at ``c`` (metres), long axis ``u``, short axis ``v`` (unit 3-vectors); ``urange`` crops
        the texture along u so a short quad keeps the texture's scale."""
        if strength <= 0:
            return
        key = self.mat(shape, cls)
        cs = []
        for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            cs.append(tuple(c[i] + u[i] * su * length / 2 + v[i] * sv * width / 2 for i in range(3)))
        self.quads.setdefault(key, []).append((cs, strength, urange))
        self.marks.append({"kind": shape, "class": cls, "cause": cause})

    def scuff(self, base, t2, n2, cause, crop_m=None):
        """A cluster of crisp streaks on a vertical face: ``base`` = (x, y, floor z) on the face, ``t2`` the
        horizontal direction along it, ``n2`` the outward normal. Texture 1.6 x 0.3 m, bottom edge 0.05 m up;
        ``crop_m`` crops the texture to a narrower face (a column) without changing its scale."""
        cl = self.cfg["scuffs"]["clusterM"]
        hm = self.cfg["scuffs"]["heightM"]
        length = cl if crop_m is None else crop_m
        u0 = 0.0 if crop_m is None else float(self.rs.rand()) * max(0.0, 1.0 - crop_m / cl)
        urange = (u0, u0 + length / cl)
        z = base[2] + SCUFF["heightM"][0] + hm / 2
        self.quad("scuff", "scuff", (base[0], base[1], z), (t2[0], t2[1], 0.0), (0.0, 0.0, 1.0), length, hm,
                  self.cfg["scuffs"]["strength"], cause, urange=urange)

    def flush(self):
        for key, lst in self.quads.items():
            me = bpy.data.meshes.new("wear_%s_%s" % key)
            verts, faces, uvs, cols = [], [], [], []
            for cs, st, ur in lst:
                base = len(verts)
                verts += [tuple(units.m(x) for x in p) for p in cs]
                faces.append((base, base + 1, base + 2, base + 3))
                uvs += [(ur[0], 0), (ur[1], 0), (ur[1], 1), (ur[0], 1)]
                cols += [(1, 1, 1, st)] * 4
            me.from_pydata(verts, [], faces)
            me.uv_layers.new(name="UVMap").data.foreach_set("uv", [c for uv in uvs for c in uv])
            ca = me.color_attributes.new("strength", "FLOAT_COLOR", "CORNER")
            ca.data.foreach_set("color", [c for col in cols for c in col])
            me.materials.append(self.mats[key])
            ob = bpy.data.objects.new("wear_%s_%s" % key, me)
            self.sc.collection.objects.link(ob)
            ob.visible_shadow = False
            self.sc.objects[ob.name] = ob


def rng_u(rs, lo, hi):
    return lo + (hi - lo) * rs.rand()


def _in_any(pt, polys, margin=0.0):
    for pl in polys:
        if P.point_in_polygon(pt, pl):
            return True
        if margin:
            for i in range(len(pl)):
                a, b = pl[i], pl[(i + 1) % len(pl)]
                if _dist_seg(pt, a, b) < margin:
                    return True
    return False


def _dist_seg(p, a, b):
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2))
    return math.hypot(p[0] - (ax + t * dx), p[1] - (ay + t * dy))


def _merge(cfg):
    out = {}
    for k, v in DEFAULT.items():
        out[k] = dict(v) if isinstance(v, dict) else v
    for k, v in (cfg or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k].update(v)
        else:
            out[k] = v
    return out


def build(sc):
    p = sc.plan
    if not p.get("wear"):
        return
    cfg = _merge(p["wear"] if isinstance(p["wear"], dict) else {})
    D = _Decals(sc, cfg)
    rs = D.rs
    ez = (0.0, 0.0, 1.0)
    Z = 0.006
    exits = {}  # storey id -> [(x, y)]
    # lanes and comb grime
    for c in p.get("connectors", []):
        if c.get("kind") != "escalator":
            continue
        g = P.escalator_geometry(p, c)
        o, t, n = c["origin"], g["t"], g["n"]
        z0 = P.storey(p, c["from"])["elevation"]
        z1 = P.storey(p, c["to"])["elevation"]
        L_all = 2 * g["landing"] + g["run"]
        ends = {"low": (g["landing"], 0.0, -1.0, z0, c["from"]), "high": (g["landing"] + g["run"], L_all, 1.0, z1, c["to"])}
        for end, (s_comb, s_out, sign, zz, sid) in ends.items():
            # s_comb: the comb teeth where the steps meet the plate; s_out: where the plate ends and the carpet begins
            L = cfg["lanes"]["lengthM"]
            cx = o[0] + t[0] * s_out + sign * t[0] * L / 2
            cy = o[1] + t[1] * s_out + sign * t[1] * L / 2
            u = (sign * t[0], sign * t[1], 0.0)  # the texture is strongest at u=0, the comb end
            D.quad("lane", "lane", (cx, cy, zz + Z), u, (n[0], n[1], 0.0), L, cfg["lanes"]["widthM"] * 1.3, cfg["lanes"]["strength"],
                   "shoe traffic off the %s comb of %s crushes and soils the pile along a 1 m exit lane" % (end, c["id"]))
            # rubber and trolley streaks on the newel sides just inside the comb
            sc_cfg = cfg["scuffs"]
            for side in (-1.0, 1.0):
                if rs.rand() > sc_cfg["combShare"]:
                    continue
                s_at = s_out - sign * rng_u(rs, 0.5, 1.1)  # on the landing, inside the plate's outer edge
                cxs = o[0] + t[0] * s_at + n[0] * side * (g["width"] / 2 + 0.05)
                cys = o[1] + t[1] * s_at + n[1] * side * (g["width"] / 2 + 0.05)
                D.scuff((cxs, cys, zz), (t[0], t[1]), (n[0] * side, n[1] * side),
                        "shoes and trolley wheels scuff the newel beside the %s comb of %s" % (end, c["id"]), crop_m=1.0)
            gd = cfg["grime"]["depthM"]
            D.quad("strip", "grime", (o[0] + t[0] * (s_comb + sign * gd * 0.6), o[1] + t[1] * (s_comb + sign * gd * 0.6), zz + Z + 0.001), (n[0], n[1], 0.0),
                   (sign * t[0], sign * t[1], 0.0), g["stepWidth"] + 0.2, gd * 1.6, cfg["grime"]["strength"],
                   "grit and rubber dragged off the %s comb of %s collect on the plate" % (end, c["id"]))
            ex = (o[0] + t[0] * (s_out + sign * 1.6), o[1] + t[1] * (s_out + sign * 1.6))
            exits.setdefault(sid, []).append(ex)
    # blotches along the walking lines between exits of each storey
    b = cfg["blotches"]
    placed = 0
    for sid, pts in exits.items():
        st = P.storey(p, sid)
        opens = [pl for _i, pl in P.slab_openings(p, sid)]
        outline = st["slab"]["polygon"]
        cen = (sum(q[0] for q in outline) / len(outline), sum(q[1] for q in outline) / len(outline))
        pts = pts + [cen]  # people also walk from each exit to the middle of the hall
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                a, bb = pts[i], pts[j]
                Ld = math.dist(a, bb)
                k = max(1, int(Ld / b["spacingM"]))
                for q in range(k):
                    f = (q + 0.5) / k
                    x = a[0] + (bb[0] - a[0]) * f + (rs.rand() - 0.5) * 1.6
                    y = a[1] + (bb[1] - a[1]) * f + (rs.rand() - 0.5) * 1.6
                    sz = b["sizeM"][0] + rs.rand() * (b["sizeM"][1] - b["sizeM"][0])
                    if placed >= b["max"] or not P.point_in_polygon((x, y), outline) or _in_any((x, y), opens, sz * 0.6):
                        continue
                    ang = rs.rand() * math.pi
                    u = (math.cos(ang), math.sin(ang), 0.0)
                    v = (-math.sin(ang), math.cos(ang), 0.0)
                    D.quad("blob", "soil", (x, y, st["elevation"] + Z - 0.001), u, v, sz * (1.0 + 0.5 * rs.rand()), sz,
                           b["strength"] * (0.7 + 0.6 * rs.rand()),
                           "soil carried along the walking line between the escalator exits on %s" % sid)
                    placed += 1
    # walls: damp at the foot, tide mark, scuffs
    dm, sf = cfg["damp"], cfg["scuffs"]
    for w in p.get("walls", []):
        st = P.storey(p, w["storey"])
        if not st.get("slab"):
            continue
        a, bpt = w["a"], w["b"]
        L = math.dist(a, bpt)
        if L < 4.0:
            continue
        t = ((bpt[0] - a[0]) / L, (bpt[1] - a[1]) / L)
        nrm = (-t[1], t[0])
        mid = ((a[0] + bpt[0]) / 2, (a[1] + bpt[1]) / 2)
        side = 1.0 if P.point_in_polygon((mid[0] + nrm[0] * 1.0, mid[1] + nrm[1] * 1.0), st["slab"]["polygon"]) else -1.0
        if not P.point_in_polygon((mid[0] + side * nrm[0], mid[1] + side * nrm[1]), st["slab"]["polygon"]):
            continue
        nv = (nrm[0] * side, nrm[1] * side, 0.0)
        face = w["thickness"] / 2 + 0.004
        opens = [(o["offset"], o["offset"] + o["width"]) for o in w.get("openings", [])]
        # scuffs where traffic turns: both wall corners and beside every door
        stops = [(0.0, 1.0)]
        stops.append((L, -1.0))
        for (o0, o1) in opens:
            stops += [(o0, -1.0), (o1, 1.0)]
        for sm, dirn in stops:
            share = sf["cornerShare"] if sm in (0.0, L) else sf["jambShare"]
            if rs.rand() > share:
                continue
            cl = min(sf["clusterM"], L - 0.2)
            cm = sm + dirn * rng_u(rs, 0.35, 0.8) * cl
            cm = min(max(cm, cl / 2 + 0.1), L - cl / 2 - 0.1)
            if any(cm - cl / 2 < o1 + 0.05 and cm + cl / 2 > o0 - 0.05 for o0, o1 in opens):
                continue
            c0 = (a[0] + t[0] * cm, a[1] + t[1] * cm)
            D.scuff((c0[0] + nv[0] * face, c0[1] + nv[1] * face, st["elevation"]), t, (nv[0], nv[1]),
                    "trolley wheels and shoes scuff the wall at the corner or jamb where traffic turns, wall %s" % w["id"])
        for _ in range(int(L // sf["midWallPerM"])):  # a few more along the run: shoulders and trolleys brush walls anywhere
            cl = min(sf["clusterM"], L - 0.2)
            cm = cl / 2 + 0.1 + rs.rand() * max(0.0, L - cl - 0.2)
            if any(cm - cl / 2 < o1 + 0.05 and cm + cl / 2 > o0 - 0.05 for o0, o1 in opens):
                continue
            c0 = (a[0] + t[0] * cm, a[1] + t[1] * cm)
            D.scuff((c0[0] + nv[0] * face, c0[1] + nv[1] * face, st["elevation"]), t, (nv[0], nv[1]),
                    "shoulders, bags and trolleys brush the wall along the run of %s" % w["id"])
        cnt = 1 + int(L // dm["perWallM"])
        for _ in range(cnt):
            ln = min(dm["lengthM"][0] + rs.rand() * (dm["lengthM"][1] - dm["lengthM"][0]), L - 0.4, 4.0)
            s0 = 0.2 + rs.rand() * max(0.01, L - ln - 0.4)
            if any(s0 < o1 + 0.3 and s0 + ln > o0 - 0.3 for o0, o1 in opens):
                continue
            sm = s0 + ln / 2
            c0 = (a[0] + t[0] * sm, a[1] + t[1] * sm)
            wd = dm["widthM"] * (0.8 + 0.4 * rs.rand())
            D.quad("strip", "damp", (c0[0] + nv[0] * face, c0[1] + nv[1] * face, st["elevation"] + Z),
                   (t[0], t[1], 0.0), (nv[0], nv[1], 0.0), ln, wd * 2, dm["strength"],
                   "capillary damp rises from the floor edge into the carpet at the foot of wall %s" % w["id"])
            var = int(rs.randint(0, 3))
            D.quad("tide%d" % var, "tide", (c0[0] + nv[0] * face, c0[1] + nv[1] * face, st["elevation"] + 0.25), (t[0], t[1], 0.0), ez, ln, dm["tideM"],
                   min(1.0, dm["strength"] * 2.2), "tide mark: the same damp wicks up the wallpaper of wall %s and leaves a wavy line" % w["id"],
                   urange=(0.0, 1.0))  # the whole texture, so its 0.3 m end ramps always show
    # columns: damp patch at some bases
    for c in p.get("columns", []):
        if rs.rand() > dm["columnShare"]:
            continue
        sz = max(c.get("size", [0.6, 0.6])) + 0.9 + rs.rand() * 0.5
        st = P.storey(p, c["from"])
        D.quad("blob", "damp", (c["at"][0], c["at"][1], st["elevation"] + Z), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), sz, sz, dm["strength"] * 0.9,
               "condensation runs down the shaft of column %s and soaks the carpet round its base" % c["id"])
    for c in p.get("columns", []):  # column arrises: scuffs on a face near a corner, where trolleys clip them
        if rs.rand() > sf["columnShare"]:
            continue
        st = P.storey(p, c["from"])
        hx, hy = c.get("size", [0.6, 0.6])[0] / 2, c.get("size", [0.6, 0.6])[1] / 2
        side = int(rs.randint(0, 4))
        nvec = [(1, 0), (0, 1), (-1, 0), (0, -1)][side]
        tvec = (-nvec[1], nvec[0])
        off = (hx if side in (0, 2) else hy) + 0.004
        D.scuff((c["at"][0] + nvec[0] * off, c["at"][1] + nvec[1] * off, st["elevation"]), tvec, nvec,
                "trolleys clip the arris of column %s" % c["id"], crop_m=min(hx, hy) * 2)
    # guard bases
    gb = cfg["guardBase"]
    for (a, bpt, z, t, nrm) in getattr(sc, "guard_runs", []):
        Lr = math.dist(a, bpt)
        mid = ((a[0] + bpt[0]) / 2 + nrm[0] * gb["widthM"] / 2, (a[1] + bpt[1]) / 2 + nrm[1] * gb["widthM"] / 2, z + Z)
        D.quad("strip", "grime", mid, (t[0], t[1], 0.0), (nrm[0], nrm[1], 0.0), Lr, gb["widthM"] * 2, gb["strength"],
               "feet kick grit against the glass shoe where the floor meets the guard")
    D.flush()
    causes = {}
    for m in D.marks:
        causes[m["cause"]] = causes.get(m["cause"], 0) + 1
    sc.info["wear"] = {"marks": len(D.marks), "causes": causes, "tints": {k: {"rgb": v, "hueDeg": hue_deg(v), "ok": tint_ok(v)} for k, v in TINTS.items()},
                       "textures": {k: os.path.join(cfg["dir"], k + ".png") for k in D.imgs}}
