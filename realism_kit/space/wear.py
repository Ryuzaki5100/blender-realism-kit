"""space.wear: wear with a cause, as alpha decals a game engine can show.

A plan with a ``wear`` block gets decal quads (one alpha PNG per shape, a few materials) laid on
floors and walls. Every mark is made by a rule that names its physical cause; the causes and the
number of marks are written to ``scene.info["wear"]`` so the element's notes can quote them.

Rules (all switchable by setting their strength to 0):

* ``lanes``     a darker traffic lane from each comb plate outward (shoes carry grit and wear the pile along
                the exit path). ``strength`` is the alpha at the comb, falling to 0 at ``lengthM``.
* ``grime``     dark band across each comb plate end (rubber and grit from the comb teeth).
* ``blotches``  1 to 3 m soil patches along the walking lines between the escalator exits of a storey.
* ``damp``      a darker, slightly glossier strip at the foot of perimeter walls (capillary rise) and a
                square patch around some column bases (condensation running down the shaft), plus the
                matching tide mark up the wall face.
* ``scuffs``    trolley and shoe scuffs on the wall just above the skirting.
* ``guardBase`` kicked grit along the foot of every glass guard (floor strip on the slab side).

Stains are yellow-brown (hue 40 to 70 degrees) or neutral grey, never red-brown. Textures are generated
from a seed (numpy), so a build is reproducible. Marks sit 3 to 7 mm proud of their surface.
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
}
ROUGH = {"soil": 0.95, "damp": 0.8, "scuff": 0.7, "grime": 0.85}
DEFAULT = {
    "seed": 11,
    "dir": "work/wear",
    "lanes": {"strength": 0.30, "lengthM": 2.6, "widthM": 1.3},
    "grime": {"strength": 0.35, "depthM": 0.4},
    "blotches": {"strength": 0.15, "sizeM": [1.0, 3.0], "spacingM": 4.0, "max": 40},
    "damp": {"strength": 0.38, "widthM": 0.6, "lengthM": [2.0, 5.0], "perWallM": 16.0, "columnShare": 0.4, "tideM": 0.5},
    "scuffs": {"strength": 0.28, "lengthM": [1.5, 4.0], "perWallM": 10.0},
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


def tint_ok(rgb):
    """Yellow-brown (hue 40 to 70) or neutral (saturation under 0.25): never red-brown."""
    mx, mn = max(rgb), min(rgb)
    sat = 0.0 if mx <= 0 else (mx - mn) / mx
    if sat < 0.25:
        return True
    h = hue_deg(rgb)
    return h is not None and 39.99 <= h <= 70.01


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


def shape_alpha(kind, rs, n=256):
    """Alpha mask 0..1, n x n (strip: n x n/4). u runs along x, v along y."""
    if kind == "lane":
        u = np.linspace(0, 1, n)[None, :]
        v = np.linspace(-1, 1, n)[:, None]
        nz = _fbm(rs, n, n, (3, 3))
        edge = 1.0 - _smooth(np.abs(v) + 0.25 * (nz - 0.5), 0.45, 1.0)
        along = (1.0 - u) ** 1.0
        return np.clip(edge * along * (0.7 + 0.6 * nz), 0, 1)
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
        d = cfg["dir"] if os.path.isabs(cfg["dir"]) else os.path.join(sc.base_dir, cfg["dir"])
        self.imgs = {k: _image("wear_" + k, shape_alpha(k, np.random.RandomState(int(cfg["seed"]) + i), 1024 if k == "strip" else 512), os.path.join(d, k + ".png"))
                     for i, k in enumerate(("lane", "blob", "strip"))}
        self.mats = {}
        self.quads = {}  # material key -> list of (corners, strength)
        self.marks = []

    def mat(self, shape, cls):
        key = (shape, cls)
        if key not in self.mats:
            self.mats[key] = _material("wear_%s_%s" % (shape, cls), TINTS[cls], ROUGH[cls], self.imgs[shape])
        return key

    def quad(self, shape, cls, c, u, v, length, width, strength, cause):
        """Quad centred at ``c`` (metres), long axis ``u``, short axis ``v`` (unit 3-vectors)."""
        if strength <= 0:
            return
        key = self.mat(shape, cls)
        cs = []
        for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            cs.append(tuple(c[i] + u[i] * su * length / 2 + v[i] * sv * width / 2 for i in range(3)))
        self.quads.setdefault(key, []).append((cs, strength))
        self.marks.append({"kind": shape, "class": cls, "cause": cause})

    def flush(self):
        for key, lst in self.quads.items():
            me = bpy.data.meshes.new("wear_%s_%s" % key)
            verts, faces, uvs, cols = [], [], [], []
            for cs, st in lst:
                base = len(verts)
                verts += [tuple(units.m(x) for x in p) for p in cs]
                faces.append((base, base + 1, base + 2, base + 3))
                uvs += [(0, 0), (1, 0), (1, 1), (0, 1)]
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
        for end, (s_comb, sign, zz, sid) in {"low": (g["landing"], -1.0, z0, c["from"]), "high": (g["landing"] + g["run"], 1.0, z1, c["to"])}.items():
            L = cfg["lanes"]["lengthM"]
            cx = o[0] + t[0] * s_comb + sign * t[0] * L / 2
            cy = o[1] + t[1] * s_comb + sign * t[1] * L / 2
            u = (sign * t[0], sign * t[1], 0.0)  # the texture is strongest at u=0, the comb end
            D.quad("lane", "soil", (cx, cy, zz + Z), u, (n[0], n[1], 0.0), L, cfg["lanes"]["widthM"], cfg["lanes"]["strength"],
                   "shoe traffic off the %s comb of %s wears and soils the pile along the exit path" % (end, c["id"]))
            gd = cfg["grime"]["depthM"]
            D.quad("strip", "grime", (o[0] + t[0] * (s_comb + sign * gd * 0.6), o[1] + t[1] * (s_comb + sign * gd * 0.6), zz + Z + 0.001), (n[0], n[1], 0.0),
                   (sign * t[0], sign * t[1], 0.0), g["stepWidth"] + 0.2, gd * 1.6, cfg["grime"]["strength"],
                   "grit and rubber dragged off the %s comb of %s collect on the plate" % (end, c["id"]))
            ex = (o[0] + t[0] * (s_comb + sign * 1.6), o[1] + t[1] * (s_comb + sign * 1.6))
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
        for kind, spec, cls_cnt in (("damp", dm, 0), ("scuff", sf, 1)):
            cnt = 1 + int(L // spec["perWallM"])
            for _ in range(cnt):
                ln = spec["lengthM"][0] + rs.rand() * (spec["lengthM"][1] - spec["lengthM"][0])
                ln = min(ln, L - 0.4)
                s0 = 0.2 + rs.rand() * max(0.01, L - ln - 0.4)
                if any(s0 < o1 + 0.3 and s0 + ln > o0 - 0.3 for o0, o1 in opens):
                    continue
                sm = s0 + ln / 2
                c0 = (a[0] + t[0] * sm, a[1] + t[1] * sm)
                if kind == "damp":
                    wd = dm["widthM"] * (0.8 + 0.4 * rs.rand())
                    D.quad("strip", "damp", (c0[0] + nv[0] * face, c0[1] + nv[1] * face, st["elevation"] + Z),
                           (t[0], t[1], 0.0), (nv[0], nv[1], 0.0), ln, wd * 2, dm["strength"],
                           "capillary damp rises from the floor edge into the carpet at the foot of wall %s" % w["id"])
                    tide = dm["tideM"]
                    D.quad("strip", "damp", (c0[0] + nv[0] * face, c0[1] + nv[1] * face, st["elevation"] + 0.1 + tide / 2),
                           (t[0], t[1], 0.0), ez, ln, tide, dm["strength"] * 0.7,
                           "tide mark: the same damp wicks up the wallpaper of wall %s" % w["id"])
                else:
                    D.quad("strip", "scuff", (c0[0] + nv[0] * face, c0[1] + nv[1] * face, st["elevation"] + 0.28), (t[0], t[1], 0.0), ez, ln, 0.26,
                           sf["strength"], "trolley wheels and shoes scuff the wall just above the skirting of %s" % w["id"])
    # columns: damp patch at some bases
    for c in p.get("columns", []):
        if rs.rand() > dm["columnShare"]:
            continue
        sz = max(c.get("size", [0.6, 0.6])) + 0.9 + rs.rand() * 0.5
        st = P.storey(p, c["from"])
        D.quad("blob", "damp", (c["at"][0], c["at"][1], st["elevation"] + Z), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), sz, sz, dm["strength"] * 0.9,
               "condensation runs down the shaft of column %s and soaks the carpet round its base" % c["id"])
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
