"""space.mesh: a small bmesh accumulator for architecture (oriented boxes, prisms with holes,
cylinders) with per-face finishes and world-scaled UVs. Lengths are METRES; the object is created in
project units through ``units.m`` so it matches every other kit module."""

import math

import bmesh
import bpy
from mathutils import Vector, geometry as mgeo

from .. import units


def _u(p):
    return Vector((units.m(p[0]), units.m(p[1]), units.m(p[2])))


class Mesh:
    def __init__(self, name, ctx):
        self.name = name
        self.ctx = ctx
        self.bm = bmesh.new()
        self.slots = []  # finish ids

    def slot(self, fid):
        if fid not in self.slots:
            self.slots.append(fid)
        return self.slots.index(fid)

    def face(self, pts, fid):
        verts = [self.bm.verts.new(_u(p)) for p in pts]
        try:
            f = self.bm.faces.new(verts)
        except ValueError:
            return None
        f.material_index = self.slot(fid)
        return f

    # -- boxes ------------------------------------------------------------------------------------
    def obox(self, origin, t, n, s, d, z, mats):
        """Oriented box: local axes ``t`` (s range), ``n`` (d range) in plan, z absolute. ``mats`` is a
        finish id, or a dict with keys x0 x1 (ends along t), y0 y1 (sides along n), z0 z1, falling
        back to 'side' then 'any'."""
        if not isinstance(mats, dict):
            mats = {"any": mats}

        def m(k):
            return mats.get(k) or mats.get("side" if k[0] in "xy" else "cap") or mats.get("any")

        def P(si, di, zi):
            return (origin[0] + t[0] * si + n[0] * di, origin[1] + t[1] * si + n[1] * di, zi)

        s0, s1 = s
        d0, d1 = d
        z0, z1 = z
        c = {(a, b, cc): P(s0 if a == 0 else s1, d0 if b == 0 else d1, z0 if cc == 0 else z1) for a in (0, 1) for b in (0, 1) for cc in (0, 1)}
        # faces listed counter-clockwise seen from outside for a right-handed (t, n, z) frame
        self.face([c[0, 0, 0], c[0, 0, 1], c[0, 1, 1], c[0, 1, 0]], m("x0"))
        self.face([c[1, 0, 0], c[1, 1, 0], c[1, 1, 1], c[1, 0, 1]], m("x1"))
        self.face([c[0, 0, 0], c[1, 0, 0], c[1, 0, 1], c[0, 0, 1]], m("y0"))
        self.face([c[0, 1, 0], c[0, 1, 1], c[1, 1, 1], c[1, 1, 0]], m("y1"))
        self.face([c[0, 0, 0], c[0, 1, 0], c[1, 1, 0], c[1, 0, 0]], m("z0"))
        self.face([c[0, 0, 1], c[1, 0, 1], c[1, 1, 1], c[0, 1, 1]], m("z1"))

    def box(self, centre, size, mats, rot_deg=0.0):
        r = math.radians(rot_deg)
        t = (math.cos(r), math.sin(r))
        n = (-t[1], t[0])
        self.obox((centre[0], centre[1]), t, n, (-size[0] / 2, size[0] / 2), (-size[1] / 2, size[1] / 2),
                  (centre[2] - size[2] / 2, centre[2] + size[2] / 2), mats)

    def beam(self, p0, p1, width, depth, mats, up=(0, 0, 1)):
        """Rectangular bar from p0 to p1 (3D) with a ``width`` x ``depth`` section (width horizontal).
        Used for inclined truss members and glass panels."""
        a, b = Vector(p0), Vector(p1)
        ax = (b - a).normalized()
        side = Vector(up).cross(ax)  # (ax, side, nrm) is right-handed, like (t, n, z) in obox
        if side.length < 1e-6:
            side = Vector((1, 0, 0))
        side.normalize()
        nrm = ax.cross(side).normalized()
        L = (b - a).length
        if not isinstance(mats, dict):
            mats = {"any": mats}

        def m(k):
            return mats.get(k) or mats.get("side" if k[0] in "xy" else "cap") or mats.get("any")

        def P(si, wi, di):
            q = a + ax * (si * L) + side * (wi * width / 2) + nrm * (di * depth / 2)
            return (q.x, q.y, q.z)

        c = {(i, j, k): P(i, 2 * j - 1, 2 * k - 1) for i in (0, 1) for j in (0, 1) for k in (0, 1)}
        # frame (ax, side, nrm): same winding as obox with (t, n, z) -> (ax, side, nrm)
        self.face([c[0, 0, 0], c[0, 0, 1], c[0, 1, 1], c[0, 1, 0]], m("x0"))
        self.face([c[1, 0, 0], c[1, 1, 0], c[1, 1, 1], c[1, 0, 1]], m("x1"))
        self.face([c[0, 0, 0], c[1, 0, 0], c[1, 0, 1], c[0, 0, 1]], m("y0"))
        self.face([c[0, 1, 0], c[0, 1, 1], c[1, 1, 1], c[1, 1, 0]], m("y1"))
        self.face([c[0, 0, 0], c[0, 1, 0], c[1, 1, 0], c[1, 0, 0]], m("z0"))
        self.face([c[0, 0, 1], c[1, 0, 1], c[1, 1, 1], c[0, 1, 1]], m("z1"))

    def cyl(self, p0, p1, r, mat, segments=12, caps=True):
        a, b = Vector(p0), Vector(p1)
        ax = (b - a).normalized()
        ref = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
        u = ax.cross(ref).normalized()
        v = ax.cross(u).normalized()
        ring_a, ring_b = [], []
        for i in range(segments):
            ang = 2 * math.pi * i / segments
            off = u * (math.cos(ang) * r) + v * (math.sin(ang) * r)
            ring_a.append(a + off)
            ring_b.append(b + off)
        for i in range(segments):
            j = (i + 1) % segments
            self.face([tuple(ring_a[i]), tuple(ring_a[j]), tuple(ring_b[j]), tuple(ring_b[i])], mat)
        if caps:
            self.face([tuple(p) for p in reversed(ring_a)], mat)
            self.face([tuple(p) for p in ring_b], mat)

    def quad(self, pts, fid):
        return self.face(pts, fid)

    # -- prisms -----------------------------------------------------------------------------------
    def prism(self, outline, z0, z1, holes=(), top=None, bottom=None, side=None, hole_side=None):
        """Extruded polygon ``outline`` (any winding) with ``holes`` between z0 and z1. ``top``,
        ``bottom``, ``side`` are finish ids (``hole_side`` for the walls of the holes, default side)."""
        from . import plan as P

        outline = P.orient(outline, True)
        holes = [P.orient(h, False) for h in holes]
        loops = [outline] + holes
        flat = [[Vector((p[0], p[1], 0.0)) for p in lp] for lp in loops]
        tris = mgeo.tessellate_polygon(flat)
        pts = [p for lp in loops for p in lp]
        for t in tris:
            a, b, c = (pts[i] for i in t)
            cross = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if top:
                tri = (a, b, c) if cross > 0 else (a, c, b)
                self.face([(q[0], q[1], z1) for q in tri], top)
            if bottom:
                tri = (a, c, b) if cross > 0 else (a, b, c)
                self.face([(q[0], q[1], z0) for q in tri], bottom)
        for k, lp in enumerate(loops):
            fid = side if k == 0 else (hole_side or side)
            if not fid:
                continue
            for i, p in enumerate(lp):
                q = lp[(i + 1) % len(lp)]
                # outward normal = right of the direction of travel (outline ccw, holes cw)
                self.face([(p[0], p[1], z0), (q[0], q[1], z0), (q[0], q[1], z1), (p[0], p[1], z1)], fid)

    # -- finish -----------------------------------------------------------------------------------
    def finish(self, hide_viewport=False):
        if not self.bm.faces:
            self.bm.free()
            return None
        mats = [self.ctx.material(f) for f in self.slots]
        sizes = [float(m["tile_size_units"]) if "tile_size_units" in m else units.m(1.0) for m in mats]
        world_uv(self.bm, sizes)
        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        for m in mats:
            mesh.materials.append(m)
        obj = bpy.data.objects.new(self.name, mesh)
        self.ctx.collection.objects.link(obj)
        return obj


def world_uv(bm, sizes):
    """UV = metres on the face plane / tile: vertical faces run u along the wall, v up; floors and
    ceilings run u along x, v along y; any other plane uses a horizontal tangent. Coplanar pieces
    stay continuous, so a wall cut around a door keeps its pattern."""
    layer = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    bm.normal_update()
    for f in bm.faces:
        sc = sizes[min(f.material_index, len(sizes) - 1)]
        n = f.normal
        if abs(n.z) > 0.999:
            t = Vector((1, 0, 0))
        elif abs(n.z) < 1e-4:
            t = Vector((-n.y, n.x, 0)).normalized()
        else:
            t = Vector((-n.y, n.x, 0)).normalized()
        b = n.cross(t).normalized()
        if abs(n.z) > 0.999:
            b = Vector((0, 1, 0)) if n.z > 0 else Vector((0, -1, 0))
        for loop in f.loops:
            c = loop.vert.co
            loop[layer].uv = (c.dot(t) / sc, c.dot(b) / sc)
