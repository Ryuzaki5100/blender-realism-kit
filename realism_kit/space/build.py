"""space.build: assemble a plan in Blender (headless): slabs with real soffit and fascia, wells with
edge treatments (glass balustrades, solid parapets, railings), walls with openings and skirting,
columns, suspended ceilings with troffer cut-outs, troffers (emissive lens + housing), connectors.

    from realism_kit.space import build, plan
    p = plan.load("plan.json")
    scene = build.build(p, base_dir=os.path.dirname("plan.json"))
    scene.objects, scene.troffers, scene.stats

Lights are NOT created here: ``lighting.rig(scene)`` adds the area lights, world, haze and exposure.
"""

import math
import os

import bpy

from .. import units
from . import connectors, finishes, plan as P, wear
from .mesh import Mesh

DEFAULTS = {
    "skirting": {"height": 0.1, "thickness": 0.012},
    "glass": {"height": 1.1, "panel": 1.5, "gap": 0.012, "thickness": 0.012, "shoe": [0.10, 0.09], "inset": 0.14,
              "rail": 0.045, "railDrop": 0.0},
    "solid": {"height": 1.0, "thickness": 0.2},
    "railing": {"height": 1.05, "post": 0.04, "postPitch": 1.2, "rails": 3, "rail": 0.025, "inset": 0.1},
    "troffer": {"housingDepth": 0.1, "lensRecess": 0.03, "flange": 0.03, "wall": 0.012},
}


class Scene:
    """Result of a build; also the context the mesh builders use."""

    def __init__(self, plan_, base_dir):
        self.plan = plan_
        self.base_dir = base_dir
        self.collection = bpy.context.scene.collection
        self._mats = {}
        self.objects = {}
        self.troffers = []  # {"room","x","y","z","size":[sx,sy],"kelvin","lumens","rotateDeg"}
        self.stats = {}
        self.info = {}
        self.guard_runs = []  # (a, b, z, t, n) of every glass parapet run, for wear

    def finish_id(self, role_or_id):
        if role_or_id in self.plan["finishes"]:
            return role_or_id
        return self.plan["roles"][role_or_id]

    def role(self, role, default=None):
        r = self.plan["roles"].get(role)
        return r or default

    def material(self, fid):
        if fid not in self._mats:
            self._mats[fid] = finishes.make(fid, self.plan["finishes"][fid], self.base_dir)
        return self._mats[fid]

    def mesh(self, name):
        return Mesh(name, self)

    def add(self, mesh):
        obj = mesh.finish()
        if obj is not None:
            self.objects[mesh.name] = obj
        return obj


def _edge_cfg(base, over, i):
    cfg = dict(base or {})
    o = (over or {}).get(str(i))
    if o:
        cfg.update(o)
    return cfg


def _slab_edges(sc, mesh_fascia, mesh_par, outline, hole_loops, edge_default, edge_over_list, z_top, z_soffit, role_names):
    """Fascia downstands and parapets along every edge of the outline and holes."""
    loops = [(P.orient(outline, True), edge_default[0], edge_over_list[0])]
    for k, h in enumerate(hole_loops):
        loops.append((P.orient(h[1], False), edge_default[k + 1], edge_over_list[k + 1]))
    for lp, edef, eover in loops:
        for i in range(len(lp)):
            cfg = _edge_cfg(edef, eover, i)
            if not cfg:
                continue
            ux, uy, L = P.edge_unit(lp, i)
            nl = (-uy, ux)  # toward the slab material
            a = lp[i]
            depth = cfg.get("fasciaDepth", 0.0)
            if depth > 0:
                th = cfg.get("fasciaThickness", 0.1)
                fid = sc.finish_id(cfg.get("fasciaFinish", "fascia"))
                mesh_fascia.obox((a[0], a[1]), (ux, uy), nl, (0, L), (0, th), (z_soffit - depth, z_soffit),
                                 {"y0": fid, "side": fid, "any": fid})
            par = cfg.get("parapet")
            if par and par.get("type", "none") != "none":
                _parapet(sc, mesh_par, lp, i, par, z_top)


def _parapet(sc, m, lp, i, par, z):
    """One parapet run along edge i of the (possibly inset) loop ``lp`` at slab top ``z``."""
    kind = par["type"]
    dflt = dict(DEFAULTS[kind])
    dflt.update(par)
    par = dflt
    inset = par.get("inset", 0.12)
    ins = P.inset_polygon(lp, inset)
    a, b = ins[i], ins[(i + 1) % len(ins)]
    L = math.dist(a, b)
    if L < 0.05:
        return
    t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    n = (-t[1], t[0])
    h = par["height"]
    if kind == "solid":
        th = par["thickness"]
        fid = sc.finish_id(par.get("finish", "parapet"))
        m.obox(a, t, n, (0, L), (-th / 2, th / 2), (z, z + h), fid)
        cap = sc.finish_id(par.get("capFinish", "trim"))
        m.obox(a, t, n, (-0.01, L + 0.01), (-th / 2 - 0.02, th / 2 + 0.02), (z + h, z + h + 0.04), cap)
        return
    if kind == "glass":
        sc.guard_runs.append((a, b, z, t, n))
        shoe_w, shoe_h = par["shoe"]
        steel = sc.finish_id(par.get("shoeFinish", "handrail"))
        gl = sc.finish_id(par.get("finish", "glass"))
        edge = "glass_edge" if "glass_edge" in sc.plan["finishes"] else gl  # the 12 mm edge face of the sheet
        m.obox(a, t, n, (0, L), (-shoe_w / 2, shoe_w / 2), (z, z + shoe_h), steel)
        k = max(1, math.ceil(L / par["panel"]))
        pw = (L - par["gap"] * (k - 1)) / k
        for j in range(k):
            s0 = j * (pw + par["gap"])
            m.obox(a, t, n, (s0, s0 + pw), (-par["thickness"] / 2, par["thickness"] / 2), (z + shoe_h - 0.02, z + h - 0.03),
                   {"y0": gl, "y1": gl, "x0": edge, "x1": edge, "z0": edge, "z1": edge, "any": gl})
            for ss in (s0 + 0.12, s0 + pw - 0.12):  # point clamps: small steel pads
                m.obox(a, t, n, (ss - 0.03, ss + 0.03), (-0.02, 0.02), (z + h - 0.28, z + h - 0.22), steel)
        r = par["rail"] / 2
        p0 = (a[0] - t[0] * r, a[1] - t[1] * r, z + h - r)
        p1 = (b[0] + t[0] * r, b[1] + t[1] * r, z + h - r)
        m.cyl(p0, p1, r, steel, segments=14)
        return
    if kind == "railing":
        steel = sc.finish_id(par.get("finish", "handrail"))
        k = max(1, math.ceil(L / par["postPitch"]))
        pr = par["post"] / 2
        for j in range(k + 1):
            s = L * j / k
            x, y = a[0] + t[0] * s, a[1] + t[1] * s
            m.cyl((x, y, z), (x, y, z + h), pr, steel, segments=8)
        for q in range(par["rails"]):
            zz = z + h * (q + 1) / par["rails"] - par["rail"]
            m.cyl((a[0], a[1], zz), (b[0], b[1], zz), par["rail"] / 2, steel, segments=8)


def _slabs(sc):
    p = sc.plan
    for s in p["storeys"]:
        slab = s.get("slab")
        if not slab:
            continue
        z1 = s["elevation"]
        z0 = z1 - s["slabThickness"]
        openings = P.slab_openings(p, s["id"])
        outline = slab["polygon"]
        mk = sc.mesh("slab_" + s["id"])
        floor = sc.finish_id(s.get("floor", "floor"))
        soffit = sc.finish_id("soffit")
        fascia = sc.finish_id("fascia")
        mk.prism(outline, z0, z1, [pl for _i, pl in openings], top=floor, bottom=soffit, side=fascia)
        sc.add(mk)
        # edges: well edges use the well's treatment, auto cuts the plan's cutEdge
        mf = sc.mesh("fascia_" + s["id"])
        mp = sc.mesh("parapet_" + s["id"])
        defaults = [slab.get("edge")]
        overs = [slab.get("edges")]
        for oid, _pl in openings:
            w = next((w for w in p.get("wells", []) if w["id"] == oid), None)
            if w:
                defaults.append(w.get("edge"))
                overs.append(w.get("edges"))
            else:
                c = next(c for c in p["connectors"] if "cut_" + c["id"] == oid)
                defaults.append(P.cut_edge_config(p, c))
                overs.append(P.cut_edge_overrides(p, c, s["id"], _pl))
        _slab_edges(sc, mf, mp, outline, openings, defaults, overs, z1, z0, None)
        sc.add(mf)
        sc.add(mp)


def _walls(sc):
    p = sc.plan
    sk = DEFAULTS["skirting"]
    byst = {}
    for w in p.get("walls", []):
        s = P.storey(p, w["storey"])
        z0 = s["elevation"]
        top = P.wall_top_z(p, w)
        height = top - z0
        a, b = w["a"], w["b"]
        L = math.dist(a, b)
        t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        n = (-t[1], t[0])
        th = w["thickness"]
        ext = w.get("extend", th / 2.0)
        just = w.get("justify", "centre")
        d0, d1 = {"centre": (-th / 2, th / 2), "left": (0.0, th), "right": (-th, 0.0)}[just]
        fid = sc.finish_id(w.get("finish", "wall"))
        fid_b = sc.finish_id(w.get("finishB", w.get("finish", "wall")))
        endf = sc.finish_id(w.get("endFinish", w.get("finish", "wall")))
        m = byst.setdefault(w["storey"], sc.mesh("walls_" + w["storey"]))
        skm = byst.setdefault("sk" + w["storey"], sc.mesh("skirting_" + w["storey"]))
        ops = w.get("openings", [])
        for (s0, s1, zz0, zz1) in P.wall_pieces(L, ops, height):
            e0 = -ext if s0 <= 1e-6 else 0.0
            e1 = ext if s1 >= L - 1e-6 else 0.0
            m.obox(a, t, n, (s0 + e0, s1 + e1), (d0, d1), (z0 + zz0, z0 + zz1),
                   {"y1": fid, "y0": fid_b, "x0": endf, "x1": endf, "z0": endf, "z1": endf})
            if w.get("skirting", True) and zz0 <= 1e-6:
                sh, sth = sk["height"], sk["thickness"]
                f = sc.finish_id(w.get("skirtingFinish", "skirting"))
                ss0, ss1 = s0 + (e0 if e0 else 0.0), s1 + (e1 if e1 else 0.0)
                skm.obox(a, t, n, (ss0, ss1), (d1, d1 + sth), (z0, z0 + sh), f)
                skm.obox(a, t, n, (ss0, ss1), (d0 - sth, d0), (z0, z0 + sh), f)
        # door / opening frames: jambs and head in the trim finish, a little proud of both wall faces
        for o in ops:
            if not o.get("frame", True):
                continue
            fw = o.get("frameWidth", 0.06)
            tf = sc.finish_id(o.get("frameFinish", "trim"))
            s0, s1 = o["offset"], o["offset"] + o["width"]
            sill, top = o.get("sill", 0.0), o.get("sill", 0.0) + o["height"]
            dd = (d0 - 0.015, d1 + 0.015)
            km = byst.setdefault("fr" + w["storey"], sc.mesh("frames_" + w["storey"]))
            km.obox(a, t, n, (s0 - fw, s0), dd, (z0 + sill, z0 + top), tf)
            km.obox(a, t, n, (s1, s1 + fw), dd, (z0 + sill, z0 + top), tf)
            km.obox(a, t, n, (s0 - fw, s1 + fw), dd, (z0 + top, z0 + top + fw), tf)
    for k, m in byst.items():
        sc.add(m)


def _columns(sc):
    p = sc.plan
    m = sc.mesh("columns")
    for c in p.get("columns", []):
        z0 = P.storey(p, c["from"])["elevation"]
        hi = P.storey(p, c["to"])
        z1 = c.get("top", hi["elevation"] + hi["ceilingHeight"])
        fid = sc.finish_id(c.get("finish", "column"))
        x, y = c["at"]
        if c.get("shape", "rect") == "round":
            r = c["diameter"] / 2
            poly = [[x + r * math.cos(2 * math.pi * i / 28), y + r * math.sin(2 * math.pi * i / 28)] for i in range(28)]
        else:
            w, d = c["size"]
            ch = c.get("chamfer", 0.0)
            rot = math.radians(c.get("rotateDeg", 0.0))
            if ch > 0:
                loc = [(-w / 2 + ch, -d / 2), (w / 2 - ch, -d / 2), (w / 2, -d / 2 + ch), (w / 2, d / 2 - ch), (w / 2 - ch, d / 2),
                       (-w / 2 + ch, d / 2), (-w / 2, d / 2 - ch), (-w / 2, -d / 2 + ch)]
            else:
                loc = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
            poly = [[x + a * math.cos(rot) - b * math.sin(rot), y + a * math.sin(rot) + b * math.cos(rot)] for a, b in loc]
        m.prism(poly, z0, z1, top=fid, bottom=fid, side=fid)
        if c.get("base", True):  # plinth / base shoe: a thin proud collar like a painted skirting
            w2 = (c["diameter"] if c.get("shape") == "round" else max(c["size"])) + 0.02
            m.prism([[x - w2 / 2, y - w2 / 2], [x + w2 / 2, y - w2 / 2], [x + w2 / 2, y + w2 / 2], [x - w2 / 2, y + w2 / 2]],
                    z0, z0 + 0.1, top=sc.finish_id("skirting"), side=sc.finish_id("skirting"))
    sc.add(m)


def _ceilings(sc):
    p = sc.plan
    spec = DEFAULTS["troffer"]
    for r in p.get("rooms", []):
        c = r.get("ceiling") or {}
        typ = c.get("type", "grid")
        if typ == "none":
            continue
        z = P.ceiling_z(p, r)
        fin = sc.finish_id(c.get("finish", "ceiling"))
        holes = [list(h) for h in P.ceiling_holes(p, r)]
        floor_holes = [list(h) for h in holes]  # where an upper floor's opening removes this ceiling
        tr = c.get("troffers")
        lamps = P.troffer_grid(p, r) if tr else []
        sx, sy = (tr or {}).get("size", [0.6096, 1.2192])
        rot = (tr or {}).get("rotateDeg", 0)
        if rot % 180 == 90:
            sx, sy = sy, sx
        mod = c.get("module")
        if tr and mod:  # snap the fixtures to the grid cells they replace
            nx, ny = max(1, round(sx / mod)), max(1, round(sy / mod))
            lamps = [(mod * (round(x / mod - nx / 2) + nx / 2), mod * (round(y / mod - ny / 2) + ny / 2)) for x, y in lamps]
            lamps = sorted(set(lamps))
        for (x, y) in lamps:
            holes.append([[x - sx / 2, y - sy / 2], [x + sx / 2, y - sy / 2], [x + sx / 2, y + sy / 2], [x - sx / 2, y + sy / 2]])
        m = sc.mesh("ceiling_" + r["id"])
        # a ceiling faces down: the prism's bottom is the visible face; thickness is the tile (0.016)
        m.prism(r["polygon"], z, z + 0.016, holes, bottom=fin, top=fin, side=sc.finish_id("trim"), hole_side=sc.finish_id("trim"))
        sc.add(m)
        if lamps:
            hm = sc.mesh("troffers_" + r["id"])
            housing, lens, flange = sc.finish_id(tr.get("housingFinish", "fixture")), sc.finish_id(tr.get("lensFinish", "lens")), sc.finish_id(tr.get("flangeFinish", "fixture"))
            fl, wall, depth, rec = spec["flange"], spec["wall"], spec["housingDepth"], spec["lensRecess"]
            import zlib

            import numpy as np

            rng = np.random.default_rng(zlib.crc32(r["id"].encode()) ^ int(tr.get("seed", 0)))
            dead_share = float(tr.get("deadShare", 0.0))
            lens_off = sc.finish_id(tr.get("lensOffFinish", "lens_off" if "lens_off" in sc.plan["finishes"] else "fixture"))
            for (x, y) in lamps:
                dead = bool(rng.random() < dead_share)
                zr = z + 0.016
                # flange: a thin frame sitting flush with the tile face, inside the hole
                for (cx, cy, w, d) in ((x, y - sy / 2 + fl / 2, sx, fl), (x, y + sy / 2 - fl / 2, sx, fl),
                                       (x - sx / 2 + fl / 2, y, fl, sy - 2 * fl), (x + sx / 2 - fl / 2, y, fl, sy - 2 * fl)):
                    hm.box((cx, cy, z - 0.002), (w, d, 0.006), flange)
                # side walls of the recess and the back plate
                for (cx, cy, w, d) in ((x, y - sy / 2 + wall / 2, sx, wall), (x, y + sy / 2 - wall / 2, sx, wall),
                                       (x - sx / 2 + wall / 2, y, wall, sy - 2 * wall), (x + sx / 2 - wall / 2, y, wall, sy - 2 * wall)):
                    hm.box((cx, cy, z + depth / 2), (w, d, depth), housing)
                hm.box((x, y, z + depth + 0.004), (sx, sy, 0.008), housing)
                # lens: a prismatic panel recessed behind the frame
                hm.quad([(x - sx / 2 + fl, y - sy / 2 + fl, z + rec), (x - sx / 2 + fl, y + sy / 2 - fl, z + rec),
                         (x + sx / 2 - fl, y + sy / 2 - fl, z + rec), (x + sx / 2 - fl, y - sy / 2 + fl, z + rec)], lens_off if dead else lens)
                sc.troffers.append({"room": r["id"], "x": x, "y": y, "z": z + rec, "size": [sx - 2 * fl, sy - 2 * fl],
                                    "dead": dead, "kelvin": tr["kelvin"], "lumens": tr["lumens"], "spreadDeg": tr.get("spreadDeg", 150.0)})
            sc.add(hm)
        # perimeter angle: a 25 mm white trim along the ceiling edge where a wall meets it
        if c.get("perimeterTrim", True) and typ == "grid":
            tm = sc.mesh("ceiling_trim_" + r["id"])
            poly = P.orient(r["polygon"], True)
            for i in range(len(poly)):
                ux, uy, L = P.edge_unit(poly, i)
                a = poly[i]
                k = max(1, int(L / 0.5))
                for q in range(k):  # no edge trim where a void has removed the ceiling along the wall
                    q0, q1 = L * q / k, L * (q + 1) / k
                    mid = (a[0] + ux * (q0 + q1) / 2, a[1] + uy * (q0 + q1) / 2)
                    if floor_holes and wear._in_any(mid, floor_holes, 0.5):
                        continue
                    tm.obox((a[0] + ux * q0, a[1] + uy * q0), (ux, uy), (-uy, ux), (0, q1 - q0 + 0.001), (0, 0.025), (z - 0.012, z + 0.002), sc.finish_id("trim"))
            sc.add(tm)


def build(plan_, base_dir=".", fresh=True):
    """Build ``plan_`` into the current Blender scene. Returns a :class:`Scene`."""
    from .. import geometry

    errs, warns = P.validate(plan_, base_dir=base_dir)
    if errs:
        raise P.PlanError("; ".join(errs))
    if fresh:
        geometry.new_scene()
    sc = Scene(plan_, base_dir)
    sc.collection = bpy.context.scene.collection
    for k in ("fixture", "lens"):
        if k not in sc.plan["roles"] and k not in sc.plan["finishes"]:
            pass
    _slabs(sc)
    _walls(sc)
    _columns(sc)
    _ceilings(sc)
    connectors.build_all(sc)
    wear.build(sc)
    sc.stats = {
        "objects": len(sc.objects),
        "tris": sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH"),
        "troffers": len(sc.troffers),
        "warnings": warns,
    }
    return sc
