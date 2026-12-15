"""space.connectors: escalators, stairs and boxes in a plan, as parametric stand-ins or imported models.

* ``escalator``  steps (a real sawtooth), truss, glass balustrades with skirts and handrails, landing
  plates; spans any number of storeys: rise / tan(incline) of run plus a landing at each end. A
  placeholder, built from boxes: it has no newel curves, comb teeth or truss internals. Give it a
  ``model`` and the imported FBX replaces it.
* ``stair``      form ``straight`` | ``spiral`` (treads round a newel post) | ``helical`` (a wide stair
  winding round an open void).
* ``box``        a plain block (``size`` [length, width, height]) at ``origin``/``heading``.
* ``model``      an imported FBX (``fbx`` path, ``fitLengthM`` to scale the model's long axis to the
  connector's plan length, ``offsetM``, ``rotateDeg``). ``stretch`` repeats the middle of the incline.
"""

import math
import os

import bpy
from mathutils import Vector

from .. import units
from . import plan as P

RISER = 0.1875
TREAD_PITCH = 0.375


def _fin(sc, name, fallback="connector"):
    if name in sc.plan["finishes"]:
        return name
    return sc.finish_id(fallback)


def build_all(sc):
    for c in sc.plan.get("connectors", []):
        kind = c["kind"]
        if "model" in c or kind == "model":
            if _model(sc, c):
                continue
        if kind == "escalator":
            escalator(sc, c)
        elif kind == "stair":
            stair(sc, c)
        elif kind == "box":
            box(sc, c)


CLEAT_PITCH = 0.008  # m along the tread; ridge 3 mm wide, groove 5 mm wide
CLEAT_DEPTH = 0.006
DEMARC = 0.04  # yellow tread demarcation width (m)


def _steps(sc, c, g, name=None):
    """Steps of an escalator: level treads with cleat ridges (8 mm pitch, 6 mm deep) and cleated dark
    risers, each step one extruded profile across the step width. The steps are the same for the
    parametric escalator and for an imported truss that has none."""
    z0 = P.storey(sc.plan, c["from"])["elevation"]
    o = c["origin"]
    t, n = g["t"], g["n"]
    tread_f = _fin(sc, "escalator_steps", "connector")
    riser_f = _fin(sc, "escalator_riser", "handrail")
    yellow_f = _fin(sc, "escalator_yellow", "trim")
    L0, run, rise, w = g["landing"], g["run"], g["rise"], g["stepWidth"]
    nsteps = max(1, round(rise / RISER))
    riser = rise / nsteps
    tread = run / nsteps
    sw = w / 2.0 - 0.012  # clearance to the skirts
    m = sc.mesh("steps_" + c["id"])

    def pt(sv, d, z):
        return (o[0] + t[0] * sv + n[0] * d, o[1] + t[1] * sv + n[1] * d, z)

    # Cleats run front to back (along the direction of travel) so they mesh with the comb; the riser ribs are
    # vertical and interleave with them. Lateral profile: ridge top 3/8 of the pitch, groove CLEAT_DEPTH lower.
    nr = max(1, int(round(2 * sw / CLEAT_PITCH)))
    pitch = 2 * sw / nr
    prof = []  # (d, drop) along the width, left to right
    for j in range(nr):
        d0 = -sw + j * pitch
        prof += [(d0, 0.0), (d0 + 0.375 * pitch, 0.0), (d0 + 0.375 * pitch, CLEAT_DEPTH), (d0 + pitch, CLEAT_DEPTH), (d0 + pitch, 0.0)]
    prof = [prof[0]] + [q for k, q in enumerate(prof[1:], 1) if q != prof[k - 1]]
    for i in range(nsteps):
        s0 = L0 + i * tread
        zt = z0 + (i + 1) * riser
        zb = zt - riser
        s1 = s0 + tread
        for (da, ya), (db, yb) in zip(prof, prof[1:]):
            if abs(ya - yb) < 1e-9:  # flat: the top of a ridge or a groove floor, over the whole tread
                m.face([pt(s0, da, zt - ya), pt(s1, da, zt - ya), pt(s1, db, zt - ya), pt(s0, db, zt - ya)], tread_f)
            else:  # a groove wall, along the tread
                m.face([pt(s0, da, zt - ya), pt(s1, da, zt - ya), pt(s1, da, zt - yb), pt(s0, da, zt - yb)], tread_f)
            # vertical rib on the riser: ridges stand proud (offset 0), grooves sit CLEAT_DEPTH back
            oa, ob = (0.0 if ya == 0.0 else CLEAT_DEPTH), (0.0 if yb == 0.0 else CLEAT_DEPTH)
            m.face([pt(s0 + oa, da, zb), pt(s0 + ob, db, zb), pt(s0 + ob, db, zt - CLEAT_DEPTH * 0), pt(s0 + oa, da, zt)], riser_f)
        # side caps and the plain back riser (hidden by the next step)
        for dd in (-sw, sw):
            m.face([pt(s0, dd, zb), pt(s1, dd, zb), pt(s1, dd, zt), pt(s0, dd, zt)], riser_f)
        m.face([pt(s1, -sw, zb), pt(s1, sw, zb), pt(s1, sw, zt), pt(s1, -sw, zt)], riser_f)
        # 40 mm yellow demarcation along both tread sides and the back edge, 0.8 mm proud of the cleats
        zl = zt + 0.0008
        for d0, d1, a0, a1 in ((sw - DEMARC, sw, s0, s0 + tread), (-sw, -sw + DEMARC, s0, s0 + tread),
                               (-sw, sw, s0 + tread - DEMARC, s0 + tread)):
            m.face([pt(a0, d0, zl), pt(a1, d0, zl), pt(a1, d1, zl), pt(a0, d1, zl)], yellow_f)
    sc.add(m)


def _truss_clad(sc, c, g):
    """Clad truss under the steps: side panels and a bottom soffit from the step nose line down
    ``g['truss']`` metres, panel joints every 1.2 m along the slope (4 mm gaps), one finish
    (``escalator_truss``) so every unit, stretched or not, is closed underneath."""
    z0 = P.storey(sc.plan, c["from"])["elevation"]
    o = c["origin"]
    t, n = g["t"], g["n"]
    fin = _fin(sc, "escalator_truss", "escalator_steel")
    L0, run, w = g["landing"], g["run"], g["width"]
    tn = math.tan(math.radians(g["incline"]))
    depth = g["truss"]

    def z_at(sv):
        return z0 + (min(max(sv, L0), L0 + run) - L0) * tn

    m = sc.mesh("truss_" + c["id"])
    seg = 1.2 * math.cos(math.radians(g["incline"]))
    k = max(1, math.ceil(run / seg - 1e-9))
    top = RISER - 0.01  # just under the tread surface
    for i in range(k):
        s0 = L0 + i * run / k + 0.002
        s1 = L0 + (i + 1) * run / k - 0.002
        for side in (-1, 1):
            _inclined_panel(m, o, t, n, s0, s1, side * (w / 2 - 0.03), side * (w / 2 - 0.03), z_at, top - depth, top, fin, thickness=0.025)
        _inclined_deck(m, o, t, n, s0, s1, -w / 2 + 0.03, w / 2 - 0.03, z_at, top - depth - 0.03, top - depth, fin)
    sc.add(m)


def escalator(sc, c):
    p = sc.plan
    g = P.escalator_geometry(p, c)
    z0 = P.storey(p, c["from"])["elevation"]
    o = c["origin"]
    t, n = g["t"], g["n"]
    m = sc.mesh("escalator_" + c["id"])
    steel = _fin(sc, "escalator_steel")
    alu = _fin(sc, "escalator_steps", "connector")
    glass = _fin(sc, "glass", "glass")
    rubber = _fin(sc, "rubber", "handrail")
    skirt = _fin(sc, "escalator_skirt", "handrail")
    yellow = _fin(sc, "escalator_yellow", "connector")
    L0, run, rise, w = g["landing"], g["run"], g["rise"], g["stepWidth"]
    tn = math.tan(math.radians(g["incline"]))
    sw = w / 2.0
    bal = g["balustrade"]
    total_w = g["width"]

    def z_at(s):
        if s <= L0:
            return z0
        if s >= L0 + run:
            return z0 + rise
        return z0 + (s - L0) * tn

    _steps(sc, c, g)
    # truss: an inclined box under the steps, flat boxes under the landings
    ends = (L0 - 0.15, L0 + run + 0.15)
    za, zb = z0 - 0.08, z0 + rise - 0.08
    pa = (o[0] + t[0] * ends[0], o[1] + t[1] * ends[0], z0 - 0.05 + (-0.0))
    pb = (o[0] + t[0] * ends[1], o[1] + t[1] * ends[1], z0 + rise - 0.05)
    th = g["truss"]
    m.beam((o[0] + t[0] * L0, o[1] + t[1] * L0, z0 - th * 0.5), (o[0] + t[0] * (L0 + run), o[1] + t[1] * (L0 + run), z0 + rise - th * 0.5),
           total_w, th, steel, up=(0, 0, 1))
    # landings: flat plates level with the floor; yellow comb strips at the step edge
    for (s0, s1, zz) in ((0.0, L0, z0), (L0 + run, g["length"], z0 + rise)):
        m.obox(o, t, n, (s0, s1), (-total_w / 2, total_w / 2), (zz - 0.04, zz + 0.004), steel)
    for s0, zz in ((L0 - 0.1, z0), (L0 + run, z0 + rise)):
        m.obox(o, t, n, (s0, s0 + 0.1), (-sw, sw), (zz - 0.01, zz + 0.012), yellow)
    # balustrades on both sides
    for side in (-1, 1):
        d_in = side * sw
        d_out = side * (sw + bal)
        lo, hi = min(d_in, d_out), max(d_in, d_out)
        # skirt guard beside the steps, outer cladding up to the deck
        for (s0, s1) in ((0.0, L0), (L0, L0 + run), (L0 + run, g["length"])):
            if s0 == L0:
                a = (o[0] + t[0] * s0 + n[0] * (d_in + side * 0.02), o[1] + t[1] * s0 + n[1] * (d_in + side * 0.02))
                b = (o[0] + t[0] * s1 + n[0] * (d_in + side * 0.02), o[1] + t[1] * s1 + n[1] * (d_in + side * 0.02))
                za_, zb_ = z0, z0 + rise
                _inclined_panel(m, o, t, n, s0, s1, d_in + side * 0.02, d_in + side * 0.02, z_at, 0.0, 0.22, skirt)
                _inclined_panel(m, o, t, n, s0, s1, d_out, d_out, z_at, -th * 0.5, 0.55, steel)
                # deck: a 60 mm inclined cap across the balustrade width
                _inclined_deck(m, o, t, n, s0, s1, lo, hi, z_at, 0.55, 0.62, steel)
                _inclined_panel(m, o, t, n, s0, s1, d_in + side * 0.06, d_in + side * 0.06, z_at, 0.62, 1.05, glass, thickness=0.012)
                _rail(m, o, t, n, s0, s1, (d_in + d_out) / 2, z_at, 1.05, rubber)
            else:
                za_ = z0 if s0 == 0.0 else z0 + rise
                _flat_balustrade(m, o, t, n, s0, s1, lo, hi, d_in, d_out, za_, steel, glass, rubber, skirt)
    sc.add(m)


def _pt(o, t, n, s, d, z):
    return (o[0] + t[0] * s + n[0] * d, o[1] + t[1] * s + n[1] * d, z)


def _inclined_panel(m, o, t, n, s0, s1, d0, d1, z_at, zlo, zhi, fid, thickness=0.02):
    """Vertical panel at lateral offset d (a thin box) between s0 and s1 following the incline."""
    a = _pt(o, t, n, s0, d0, z_at(s0))
    b = _pt(o, t, n, s1, d1, z_at(s1))
    lo = (a[0], a[1], a[2] + zlo)
    hi_ = (b[0], b[1], b[2] + zlo)
    h = zhi - zlo
    mid_a = (a[0], a[1], a[2] + zlo + h / 2)
    mid_b = (b[0], b[1], b[2] + zlo + h / 2)
    m.beam(mid_a, mid_b, thickness, h, fid, up=(n[0], n[1], 0.0))


def _inclined_deck(m, o, t, n, s0, s1, dlo, dhi, z_at, zlo, zhi, fid):
    a = _pt(o, t, n, s0, (dlo + dhi) / 2, z_at(s0) + (zlo + zhi) / 2)
    b = _pt(o, t, n, s1, (dlo + dhi) / 2, z_at(s1) + (zlo + zhi) / 2)
    m.beam(a, b, abs(dhi - dlo), zhi - zlo, fid, up=(0, 0, 1))


def _rail(m, o, t, n, s0, s1, d, z_at, zh, fid):
    a = _pt(o, t, n, s0, d, z_at(s0) + zh + 0.03)
    b = _pt(o, t, n, s1, d, z_at(s1) + zh + 0.03)
    m.beam(a, b, 0.07, 0.05, fid, up=(0, 0, 1))


def _flat_balustrade(m, o, t, n, s0, s1, lo, hi, d_in, d_out, z, steel, glass, rubber, skirt):
    m.obox(o, t, n, (s0, s1), (lo, hi), (z + 0.0, z + 0.62), steel)
    m.obox(o, t, n, (s0, s1), ((lo + hi) / 2 - 0.006, (lo + hi) / 2 + 0.006), (z + 0.62, z + 1.05), glass)
    m.obox(o, t, n, (s0, s1), ((lo + hi) / 2 - 0.035, (lo + hi) / 2 + 0.035), (z + 1.05, z + 1.1), rubber)


def _bisect_copy(obj_mesh_name, bm_src, axis_co, keep):
    import bmesh

    bm = bm_src.copy()
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-7, plane_co=axis_co, plane_no=(1, 0, 0), clear_inner=(keep == "high"), clear_outer=(keep == "low"))
    return bm


def _drop_duplicate_faces(bm):
    """Weld coincident vertices and delete faces that share all their vertices with another (doubled
    faces where slices overlap)."""
    import bmesh

    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-6)
    bm.verts.index_update()
    seen, dead = set(), []
    for f in bm.faces:
        key = tuple(sorted(v.index for v in f.verts))
        if key in seen:
            dead.append(f)
        seen.add(key)
    if dead:
        bmesh.ops.delete(bm, geom=dead, context="FACES")


def _stretch_into(sc, meshes, root, c, mod, scale_m, size_x, lo_x, extra):
    """Rebuild the imported meshes as low part + repeated middle + high part. Model space: the long
    axis is x, the incline rises at ``inclineDeg``; the middle repeats every ``periodSteps`` steps so the
    tread phase is kept. Returns the new objects (the originals are removed)."""
    import bmesh

    incl = math.tan(math.radians(c.get("inclineDeg", P.ESCALATOR_DEFAULTS["inclineDeg"])))
    step_m = TREAD_PITCH * math.cos(math.radians(c.get("inclineDeg", 30.0)))
    period_steps = int(mod.get("periodSteps", 12))
    dx = period_steps * step_m / scale_m  # model units
    mid = lo_x + size_x / 2.0
    xa, xb = mid - dx / 2.0, mid + dx / 2.0
    reps = extra
    new = []
    for o in meshes:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.transform(bm, matrix=o.matrix_world, verts=bm.verts)
        low = _bisect_copy(o.name, bm, (xa, 0, 0), "low")
        high = _bisect_copy(o.name, bm, (xb, 0, 0), "high")
        midbm = _bisect_copy(o.name, bm, (xb, 0, 0), "low")
        midbm2 = _bisect_copy(o.name, midbm, (xa, 0, 0), "high")
        midbm.free()
        out = bmesh.new()
        mats = list(o.data.materials)

        def add(src, shift):
            m = {}
            for v in src.verts:
                m[v] = out.verts.new((v.co.x + shift[0], v.co.y + shift[1], v.co.z + shift[2]))
            for f in src.faces:
                try:
                    nf = out.faces.new([m[v] for v in f.verts])
                    nf.material_index = f.material_index
                    nf.smooth = f.smooth
                except ValueError:
                    pass

        add(low, (0, 0, 0))
        for k in range(reps):
            add(midbm2, ((k) * dx, 0, (k) * dx * incl))
        add(high, (reps * dx, 0, reps * dx * incl))
        for b_ in (bm, low, high, midbm2):
            b_.free()
        _drop_duplicate_faces(out)
        me = bpy.data.meshes.new(o.name + "_st")
        out.to_mesh(me)
        out.free()
        for m_ in mats:
            me.materials.append(m_)
        ob = bpy.data.objects.new(o.name + "_st", me)
        sc.collection.objects.link(ob)
        ob.parent = root
        new.append(ob)
    for o in meshes:
        bpy.data.objects.remove(o)
    return new


def _model(sc, c):
    mod = c.get("model") or {}
    path = mod.get("fbx") or c.get("fbx")
    if not path:
        return False
    full = path if os.path.isabs(path) else os.path.join(sc.base_dir, path)
    if not os.path.exists(full):
        sc.info.setdefault("missingModels", []).append(path)
        return False
    before = set(bpy.data.objects)
    try:
        bpy.ops.wm.fbx_import(filepath=full)
    except (AttributeError, RuntimeError):
        bpy.ops.import_scene.fbx(filepath=full)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    own_steps = c["kind"] == "escalator" and mod.get("steps", True)
    if own_steps:  # the model's deck is a smooth ramp; the kit builds cleated steps in its place
        for o in [o for o in meshes if "deck" in o.name]:
            meshes.remove(o)
            new.remove(o)
            bpy.data.objects.remove(o)
    if not meshes:
        return False
    root = bpy.data.objects.new("model_" + c["id"], None)
    sc.collection.objects.link(root)
    bpy.context.view_layer.update()
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for o in meshes:
        for corner in o.bound_box:
            w = o.matrix_world @ Vector(corner)
            lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)))
            hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
    size = hi - lo
    # imported scale: the model's long axis (x) is ``modelLengthM`` metres in the plan (a one-storey unit)
    scale = mod.get("scale") or units.m(mod.get("modelLengthM", 10.8)) / size.x
    g = P.escalator_geometry(sc.plan, c) if c["kind"] == "escalator" else None
    span_info = {}
    stretched = False
    others = [o for o in new if o.type != "MESH"]
    if g and mod.get("stretch", True) and g["storeysSpanned"] > 1:
        extra = (g["storeysSpanned"] - 1) * int(round(2))  # two half-storey repeats per extra storey
        meshes = _stretch_into(sc, meshes, root, c, mod, scale / units.m(1.0), size.x, lo.x, extra)
        span_info = {"stretchRepeats": extra}
        stretched = True
    if stretched:
        for o in others:
            bpy.data.objects.remove(o)  # the import's empties carried the unit conversion, already applied
    else:
        for o in new:
            if o.parent is None:
                o.parent = root
    # replace the model's own materials with plan finishes (by material name)
    mmap = mod.get("materialMap") or {}
    for o in meshes:
        for i, slot in enumerate(o.material_slots):
            if slot.material is not None and slot.material.name.split(".0")[0] in mmap:
                slot.material = sc.material(sc.finish_id(mmap[slot.material.name.split(".0")[0]]))
    for o in meshes:  # clear glass: flat shading, no imported custom normals (they make a thin sheet mirror like chrome)
        if any(sl.material is not None and sl.material.get("finish_kind") == "glass" for sl in o.material_slots):
            me = o.data
            for a in [a for a in me.attributes if a.name in ("custom_normal", ".custom_normal")]:
                me.attributes.remove(a)
            me.shade_flat()
    root.scale = (scale,) * 3
    h = math.radians(mod.get("rotateDeg", c.get("heading", 0.0)))
    root.rotation_euler = (0, 0, h)
    o_ = c["origin"]
    z0 = P.storey(sc.plan, c["from"])["elevation"]
    off = mod.get("offsetM", [0, 0, 0])
    ax = (math.cos(h), math.sin(h))
    shift = -lo.x * scale  # put the low end of the model at the origin
    root.location = (units.m(o_[0] + off[0]) + ax[0] * shift, units.m(o_[1] + off[1]) + ax[1] * shift, units.m(z0 + off[2]))
    _glass_edges(sc, c, [o for o in meshes if any(sl.material is not None and sl.material.get("finish_kind") == "glass" for sl in o.material_slots)])
    if own_steps:
        gg = P.escalator_geometry(sc.plan, c)
        _steps(sc, c, gg)
        _truss_clad(sc, c, gg)
        span_info["seamsS"] = P.model_seams(sc.plan, c, mod)
    sc.objects["model_" + c["id"]] = root
    sc.info.setdefault("models", {})[c["id"]] = {"fbx": path, "bboxModel": [round(v, 4) for v in size], "scale": scale, **span_info}
    return True


GLASS_EDGE = 0.012  # edge face of a glass sheet (m)


def _glass_edges(sc, c, objs):
    """A 12 mm edge face along the FREE boundary of every imported glass sheet (an edge used by one face,
    matched by position so the welded slice joins of a stretched unit stay clear), finish ``glass_edge``."""
    if not objs:
        return
    bpy.context.view_layer.update()
    fid = _fin(sc, "glass_edge", "glass")
    m = sc.mesh("glass_edges_" + c["id"])
    key = lambda v: (round(v.x, 5), round(v.y, 5), round(v.z, 5))  # noqa: E731
    count = 0
    for o in objs:
        me = o.data
        mw = o.matrix_world
        wv = [mw @ v.co for v in me.vertices]
        use = {}
        for poly in me.polygons:
            nrm = (mw.to_3x3() @ poly.normal).normalized()
            idx = list(poly.vertices)
            for i in range(len(idx)):
                a, b = idx[i], idx[(i + 1) % len(idx)]
                k = tuple(sorted((key(wv[a]), key(wv[b]))))
                use.setdefault(k, []).append((a, b, nrm))
        for k, lst in use.items():
            if len(lst) != 1:
                continue
            a, b, nrm = lst[0]
            pa, pb = wv[a], wv[b]
            h = units.m(GLASS_EDGE) / 2.0
            pts = [pa + nrm * h, pb + nrm * h, pb - nrm * h, pa - nrm * h]
            m.face([tuple(units.to_metres(c_) for c_ in (q.x, q.y, q.z)) for q in pts], fid)
            count += 1
    sc.info.setdefault("glassEdges", {})[c["id"]] = count
    sc.add(m)


def stair(sc, c):
    form = c["form"]
    p = sc.plan
    lo = P.storey(p, c["from"])["elevation"]
    hi = P.storey(p, c["to"])["elevation"]
    rise = hi - lo
    riser = c.get("riser", 0.17)
    n = max(2, round(rise / riser))
    riser = rise / n
    fin = _fin(sc, "stair_treads", "connector")
    steel = _fin(sc, "stair_steel", "connector")
    m = sc.mesh("stair_" + c["id"])
    if form == "straight":
        w = c.get("width", 1.2)
        tread = c.get("tread", 0.28)
        h = math.radians(c.get("heading", 0.0))
        t = (math.cos(h), math.sin(h))
        nn = (-t[1], t[0])
        o = c["origin"]
        for i in range(n):
            m.obox(o, t, nn, (i * tread, (i + 1) * tread), (-w / 2, w / 2), (lo + i * riser, lo + (i + 1) * riser), {"z1": fin, "any": steel})
    else:
        cx, cy = c["centre"]
        r_out = c.get("outerRadius", 1.2 if form == "spiral" else c.get("voidRadius", 2.0) + c.get("width", 1.2))
        r_in = c.get("newelDiameter", 0.2) / 2 if form == "spiral" else c.get("voidRadius", 2.0)
        sweep = math.radians(c.get("sweepDeg", 360.0 * (n / (16.0 if form == "spiral" else 28.0))))
        a0 = math.radians(c.get("startDeg", 0.0))
        sign = -1 if c.get("clockwise") else 1
        da = sweep / n
        segs = 3
        for i in range(n):
            pts_o = [[cx + r_out * math.cos(a0 + sign * (i + k / segs) * da), cy + r_out * math.sin(a0 + sign * (i + k / segs) * da)] for k in range(segs + 1)]
            pts_i = [[cx + r_in * math.cos(a0 + sign * (i + k / segs) * da), cy + r_in * math.sin(a0 + sign * (i + k / segs) * da)] for k in range(segs + 1)]
            poly = pts_o + list(reversed(pts_i))
            m.prism(poly, lo + i * riser, lo + (i + 1) * riser, top=fin, bottom=steel, side=steel)
        if form == "spiral":
            m.cyl((cx, cy, lo), (cx, cy, hi + 1.0), r_in * 0.999, steel, segments=16)
        if form == "helical":  # outer balustrade rail following the helix
            for i in range(n):
                a = a0 + sign * i * da
                b = a0 + sign * (i + 1) * da
                za, zb = lo + (i + 1) * riser + 1.0, lo + (i + 2) * riser + 1.0
                m.cyl((cx + r_out * math.cos(a), cy + r_out * math.sin(a), za), (cx + r_out * math.cos(b), cy + r_out * math.sin(b), zb), 0.025, steel, segments=8)
    sc.add(m)


def box(sc, c):
    lo = P.storey(sc.plan, c["from"])["elevation"]
    L, W, H = c["size"]
    h = math.radians(c.get("heading", 0.0))
    t = (math.cos(h), math.sin(h))
    m = sc.mesh("box_" + c["id"])
    m.obox(c["origin"], t, (-t[1], t[0]), (0, L), (-W / 2, W / 2), (lo, lo + H), _fin(sc, "connector"))
    sc.add(m)
