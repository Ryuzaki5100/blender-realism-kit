"""geometry: bmesh helpers for building meshes in project units (Blender 5.x).

Extracted from a game project's ``kit.py`` and ``props.py``. Lengths are in modelling units; use
``realism_kit.units.m(metres)`` to size things in metres. Blender is Z-up. Pivot convention used by
:func:`ground`: centre of the footprint, lowest point at Z = 0.

Parts:
    new_scene, parse_color, get_material      scene and materials
    bm_box, finish_mesh, add_box, world_uv    boxes, mesh objects, world-scaled UVs
    add_marker                                named empties (sockets, anchors)
    bevel, edge_wear_attribute                bevels and a per-vertex wear attribute
    Parts                                     assemble props from boxes, lathes, lofts, tubes, slabs
    tri_count, tri_budget, ngon_count, bounds, ground, seat_on_back, rr_loop
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from . import units

# Per-vertex vector attribute written by Parts.solid / Parts.loft (read by the "leaf" prop material).
AUX_ATTRIBUTE = "leafuv"
DEFAULT_TILE_M = 1.0


def new_scene():
    """Empty scene with no objects and no orphan data, so reruns rebuild identically."""
    bpy.ops.wm.read_homefile(use_empty=True)
    for coll in (bpy.data.meshes, bpy.data.materials):
        for block in list(coll):
            coll.remove(block)
    return bpy.context.scene


def parse_color(value):
    """Linear RGB 3-tuple from a float list (already linear) or an sRGB hex string
    ('#F2F5E6' / 'F2F5E6'). Hex is converted sRGB -> linear for node inputs."""
    if isinstance(value, str):
        h = value.strip().lstrip("#")
        if len(h) != 6:
            raise ValueError("bad hex colour: " + repr(value))
        chans = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
        return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in chans)
    return tuple(float(c) for c in value[:3])


def get_material(key, color=None):
    """Material named ``key``: the existing one, or a new Principled material (optionally with a
    base ``color``: hex string or linear triple)."""
    mat = bpy.data.materials.get(key)
    if mat is None:
        mat = bpy.data.materials.new(key)
        mat.use_nodes = True
        if color is not None:
            node = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            node.inputs["Base Color"].default_value = (*parse_color(color), 1.0)
    return mat


def _material(item):
    """A bpy Material as is, or the named one (created when missing)."""
    return item if isinstance(item, bpy.types.Material) else get_material(item)


def _tile_size_of(material, fallback):
    """Tile size in units for a material: its ``tile_size_units`` custom property when it has one."""
    if isinstance(material, bpy.types.Material) and "tile_size_units" in material:
        return float(material["tile_size_units"])
    return fallback


def world_uv(bm, tile_sizes):
    """World-scaled box-projected UVs: 1 UV unit == the face material's tile size.

    ``tile_sizes``: tile size in units per material slot (a face uses the last entry when its slot
    is out of range). Each face is projected along its dominant normal axis using local
    coordinates, so a texture tile covers the same physical size on every mesh built this way.
    """
    layer = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    default = units.m(DEFAULT_TILE_M)
    sizes = list(tile_sizes) or [default]
    bm.normal_update()
    for f in bm.faces:
        scale = sizes[min(f.material_index, len(sizes) - 1)]
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for loop in f.loops:
            c = loop.vert.co
            if ax == 0:
                u, v = c.y, c.z
            elif ax == 1:
                u, v = c.x, c.z
            else:
                u, v = c.x, c.y
            loop[layer].uv = (u / scale, v / scale)


def bm_box(bm, size, center=(0.0, 0.0, 0.0), material_index=0):
    """Append an axis-aligned box (units) to ``bm``; returns its faces."""
    res = bmesh.ops.create_cube(bm, size=1.0)
    for v in res["verts"]:
        v.co = Vector(
            (
                v.co.x * size[0] + center[0],
                v.co.y * size[1] + center[1],
                v.co.z * size[2] + center[2],
            )
        )
    faces = list({f for v in res["verts"] for f in v.link_faces})
    for f in faces:
        f.material_index = material_index
    return faces


def finish_mesh(name, bm, materials, tile_sizes=None):
    """Turn ``bm`` into a linked mesh object with UVs and material slots, then free it.

    ``materials``: slot order; each a bpy Material or a name (created when missing).
    ``tile_sizes``: per-slot tile size in units for the world UVs; by default a material's
    ``tile_size_units`` custom property (set by ``materials.build``), else ``DEFAULT_TILE_M``.
    """
    mats = [_material(k) for k in materials]
    if tile_sizes is None:
        fallback = units.m(DEFAULT_TILE_M)
        tile_sizes = [_tile_size_of(mt, fallback) for mt in mats]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    world_uv(bm, tile_sizes)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    for mat in mats:
        mesh.materials.append(mat)
    return obj


def add_box(name, size, materials, center=(0.0, 0.0, 0.0), face_materials=None, tile_sizes=None):
    """Box mesh object via bmesh. ``size`` = (x, y, z) in units, centred on ``center``.

    ``materials``: slot order. ``face_materials``: optional {face_index: slot_index}.
    """
    bm = bmesh.new()
    bm_box(bm, size, center)
    bm.faces.ensure_lookup_table()
    if face_materials:
        for idx, slot in face_materials.items():
            bm.faces[idx].material_index = slot
    return finish_mesh(name, bm, materials, tile_sizes)


def add_marker(name, position, facing, prefix="SOCKET_", display_size_m=0.1):
    """Empty ``<prefix><name>`` at a position in units (Blender axes), arrow along ``facing``
    (stored as the custom property ``facing``)."""
    empty = bpy.data.objects.new(prefix + name, None)
    empty.empty_display_type = "ARROWS"
    empty.empty_display_size = units.m(display_size_m)
    empty.location = Vector(position)
    empty["facing"] = facing
    bpy.context.scene.collection.objects.link(empty)
    return empty


def tri_count(objs):
    total = 0
    for obj in objs:
        if obj.type == "MESH":
            total += sum(len(p.vertices) - 2 for p in obj.data.polygons)
    return total


def bounds(objs):
    """World-space (min, max) over mesh objects, Blender axes, in units."""
    pts = [obj.matrix_world @ Vector(c) for obj in objs if obj.type == "MESH" for c in obj.bound_box]
    lo = Vector((min(p[i] for p in pts) for i in range(3)))
    hi = Vector((max(p[i] for p in pts) for i in range(3)))
    return lo, hi


def report(objs):
    """``{"size_units": [x, y, z], "size_m": [x, y, z], "tris": n}`` (Blender axes)."""
    bpy.context.view_layer.update()
    lo, hi = bounds(objs)
    d = hi - lo
    return {
        "size_units": [round(d.x, 4), round(d.y, 4), round(d.z, 4)],
        "size_m": [round(units.to_metres(c), 4) for c in d],
        "tris": tri_count(objs),
    }





def bevel(obj, width, segments=2):
    """Bevel every edge of a mesh object (bmesh, in place; UVs and materials are kept)."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.bevel(
        bm, geom=list(bm.edges), offset=width, segments=segments, affect="EDGES", profile=0.5
    )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj


def edge_wear_attribute(obj, name="edge_wear"):
    """Per-vertex FLOAT attribute 0..1: the sharpest adjacent edge angle / 90 deg, clamped, then
    smoothed once over neighbours. Read it in a material with an Attribute node
    (attribute_type GEOMETRY, name `name`): high on bevelled/convex edges, 0 on flat areas."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    raw = []
    for v in bm.verts:
        ang = 0.0
        for e in v.link_edges:
            if len(e.link_faces) == 2:
                ang = max(ang, e.calc_face_angle(0.0))
        raw.append(min(1.0, ang / (math.pi / 2)))
    vals = []
    for v in bm.verts:
        nb = [raw[e.other_vert(v).index] for e in v.link_edges]
        vals.append(0.5 * raw[v.index] + 0.5 * (sum(nb) / len(nb) if nb else 0.0))
    bm.free()
    attr = obj.data.attributes.get(name) or obj.data.attributes.new(name, "FLOAT", "POINT")
    attr.data.foreach_set("value", vals)
    return attr


def tri_budget(objs, max_tris):
    """Triangle count of `objs`; raises ValueError (with the count) when above max_tris."""
    n = tri_count(objs)
    if n > max_tris:
        raise ValueError("triangle budget exceeded: %d > %d" % (n, max_tris))
    return n


def ground(obj):
    """Bake the object's transform into its mesh, then put the lowest point at Z=0 and the
    origin at the centre of the footprint (floor_centre pivot); object ends at the world origin."""
    me = obj.data
    me.transform(obj.matrix_world)
    obj.matrix_world = Matrix.Identity(4)
    zs = [v.co.z for v in me.vertices]
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    shift = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs)))
    me.transform(Matrix.Translation(-shift))
    me.update()
    return obj


class Parts:
    """Assemble a prop from closed solids in one bmesh. Each part is created, optionally bevelled,
    transformed, assigned a material slot index and merged. Finish with `finish(name)`, which
    triangulates n-gons (no face above 4 verts), smooths flagged parts and gives world UVs.
    ``materials``: slot order (bpy Materials or names); ``tile_sizes``: see :func:`finish_mesh`."""

    def __init__(self, materials, tile_sizes=None):
        self.keys = list(materials)
        self.tile_sizes = tile_sizes
        self.bm = bmesh.new()
        self._layer()  # made up front: adding a layer later would invalidate live vertices

    def _add(self, verts, mat, matrix=None, smooth=False, bevel=0.0, bevel_segments=1, cuts=0, deform=None):
        """Post-process freshly created `verts` (all their faces belong to the new part): bevel,
        optional grid subdivision (`cuts`) and a `deform(Vector) -> Vector` on every vertex
        (soft dents), then transform, material slot and smooth flag."""
        bm = self.bm
        faces = list({f for v in verts for f in v.link_faces})
        others = set(bm.faces) - set(faces)
        if bevel > 0.0:
            edges = list({e for v in verts for e in v.link_edges})
            bmesh.ops.bevel(
                bm,
                geom=edges,
                offset=bevel,
                segments=bevel_segments,
                affect="EDGES",
                profile=0.5,
            )
            faces = [f for f in bm.faces if f not in others]  # bevel replaces faces
        if cuts:
            edges = list({e for f in faces for e in f.edges})
            bmesh.ops.subdivide_edges(bm, edges=edges, cuts=cuts, use_grid_fill=True)
            faces = [f for f in bm.faces if f not in others]
        verts = list({v for f in faces for v in f.verts})
        if deform is not None:
            for v in verts:
                v.co = deform(v.co.copy())
        if matrix is not None:
            bmesh.ops.transform(bm, matrix=matrix, verts=verts)
        for f in faces:
            if mat is not None:
                f.material_index = mat
            f.smooth = smooth
        return faces

    def box(
        self,
        size,
        center=(0, 0, 0),
        mat=0,
        rot=None,
        bevel=0.0,
        bevel_segments=1,
        smooth=True,
        cuts=0,
        deform=None,
    ):
        """Box of `size` (x, y, z) centred at `center`; `rot` = Euler (rx, ry, rz) radians about
        the box centre (XYZ order)."""
        res = bmesh.ops.create_cube(self.bm, size=1.0)
        for v in res["verts"]:
            v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        return self._add(
            res["verts"],
            mat,
            _xf(center, rot),
            smooth=smooth,
            bevel=bevel,
            bevel_segments=bevel_segments,
            cuts=cuts,
            deform=deform,
        )

    def cylinder(self, r1, r2, height, center=(0, 0, 0), mat=0, sides=8, rot=None, smooth=True):
        """Cone frustum along local Z (r1 at the bottom, r2 at the top), centred at `center`."""
        res = bmesh.ops.create_cone(
            self.bm,
            cap_ends=True,
            cap_tris=False,
            segments=sides,
            radius1=r1,
            radius2=r2,
            depth=height,
        )
        return self._add(res["verts"], mat, _xf(center, rot), smooth=smooth)

    def lathe(self, profile, center=(0, 0, 0), mat=0, sides=16, rot=None, smooth=True):
        """Solid of revolution about Z from a closed (radius, z) profile that starts and ends on
        the axis (radius 0) so the result is a closed volume."""
        bm = self.bm
        before = set(bm.verts)
        verts = [bm.verts.new((r, 0.0, z)) for r, z in profile]
        edges = [bm.edges.new((verts[i], verts[i + 1])) for i in range(len(verts) - 1)]
        bmesh.ops.spin(
            bm,
            geom=verts + edges,
            cent=(0, 0, 0),
            axis=(0, 0, 1),
            angle=2 * math.pi,
            steps=sides,
            use_merge=True,
            use_duplicate=False,
        )
        vs = [v for v in bm.verts if v not in before]  # every ring, not just the last
        bmesh.ops.remove_doubles(bm, verts=vs, dist=1e-5)
        vs = [v for v in bm.verts if v not in before]
        return self._add(vs, mat, _xf(center, rot), smooth=smooth)

    def solid(self, points, faces, mat=0, matrix=None, smooth=False, attrs=None, sharp=()):
        """Closed solid from explicit points and index faces (outward winding not required).
        `attrs` = one (x, y, z) per point, stored in the per-vertex vector attribute AUX_ATTRIBUTE
        (read by the leaf material)."""
        vs = [self.bm.verts.new(p) for p in points]
        if attrs is not None:
            layer = self._layer()
            for v, a in zip(vs, attrs):
                v[layer] = a
        for f in faces:
            self.bm.faces.new([vs[i] for i in f])
        for i, j in sharp:  # explicit crease edges that stay sharp under smooth shading
            e = self.bm.edges.get((vs[i], vs[j]))
            if e is not None:
                e.smooth = False
        return self._add(vs, mat, matrix, smooth=smooth)

    def _layer(self):
        layers = self.bm.verts.layers.float_vector
        return layers.get(AUX_ATTRIBUTE) or layers.new(AUX_ATTRIBUTE)

    def loft(
        self, sections, mat=0, mat_fn=None, smooth=True, cap=True, wrap_rows=False, attr=None, fan_caps=False
    ):
        """Skin a list of equal-length point loops (sections) into a closed solid. mat_fn(i, j, M)
        gives the slot of the quad between row i/i+1 at loop segment j; attr(i, j) an aux vector.
        wrap_rows joins the last row to the first (a closed ring, no caps)."""
        bm = self.bm
        rows = [[bm.verts.new(p) for p in sec] for sec in sections]
        if attr is not None:
            layer = self._layer()
            for i, row in enumerate(rows):
                for j, v in enumerate(row):
                    v[layer] = attr(i, j)
        m = len(rows[0])
        n = len(rows) if wrap_rows else len(rows) - 1
        for i in range(n):
            a, b = rows[i], rows[(i + 1) % len(rows)]
            for j in range(m):
                k = (j + 1) % m
                f = bm.faces.new((a[j], a[k], b[k], b[j]))
                f.material_index = mat_fn(i, j, m) if mat_fn else mat
        if cap and not wrap_rows:
            for ring in (rows[0], rows[-1][::-1]):
                if fan_caps:  # fan triangles: repeatable, nothing for bmesh to triangulate later
                    for i in range(1, m - 1):
                        f = bm.faces.new((ring[0], ring[i], ring[i + 1]))
                        f.material_index = mat_fn(0, 0, m) if mat_fn else mat
                else:
                    f = bm.faces.new(ring)
                    f.material_index = mat_fn(0, 0, m) if mat_fn else mat
        verts = [v for row in rows for v in row]
        return self._add(verts, None, None, smooth=smooth)

    def tube(self, path, radius, mat=0, closed=False, sides=4, smooth=True, up=(0, 0, 1)):
        """Round tube along a polyline of points (closed = a ring)."""
        pts = [Vector(p) for p in path]
        n = len(pts)
        secs = []
        for i in range(n):
            a, b = pts[(i - 1) % n], pts[(i + 1) % n]
            if not closed:
                a, b = pts[max(i - 1, 0)], pts[min(i + 1, n - 1)]
            t = (b - a).normalized()
            ref = Vector(up) if abs(t.dot(Vector(up))) < 0.95 else Vector((1, 0, 0))
            u = t.cross(ref).normalized()
            w = t.cross(u).normalized()
            r = radius(i / max(n - 1, 1)) if callable(radius) else radius
            secs.append(
                [
                    pts[i] + (u * math.cos(2 * math.pi * k / sides) + w * math.sin(2 * math.pi * k / sides)) * r
                    for k in range(sides)
                ]
            )
        return self.loft(secs, mat, smooth=smooth, cap=not closed, wrap_rows=closed)

    def slab(self, outline, thickness, matrix, mat=0):
        """Prism from a 2D outline (x, y) extruded `thickness` along +Z, then transformed by
        `matrix`. The outline may be concave (torn edges); caps are ear-clipped."""
        bm = self.bm
        lo = [bm.verts.new((x, y, 0.0)) for x, y in outline]
        hi = [bm.verts.new((x, y, thickness)) for x, y in outline]
        faces = [bm.faces.new(lo), bm.faces.new(hi[::-1])]
        n = len(outline)
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new((lo[i], lo[j], hi[j], hi[i])))
        for f in faces:
            f.material_index = mat
        bmesh.ops.triangulate(bm, faces=faces[:2], quad_method="BEAUTY", ngon_method="EAR_CLIP")
        return self._add(lo + hi, mat, matrix, smooth=False)

    def text(self, body, width, height, matrix, mat=0, res=2, depth=None, bold=None):
        """Raised lettering: `body` set in Blender's built-in font, converted to a mesh, stretched
        so its ink fits `width` x `height` centred on the origin (x right, y up, ink toward +Z),
        extruded `depth` into a closed solid (so normals recalc reliably) and transformed by
        `matrix`. `res` is the curve resolution (triangles), `bold` thickens strokes. `depth` and
        `bold` default to 2.7 mm and 6.75 mm (in units through the project scale)."""
        depth = units.m(0.0027) if depth is None else depth
        bold = units.m(0.00675) if bold is None else bold
        cu = bpy.data.curves.new("txt", "FONT")
        cu.body, cu.resolution_u, cu.offset = body, res, bold
        ob = bpy.data.objects.new("txt", cu)
        bpy.context.scene.collection.objects.link(ob)
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        pts = [tuple(v.co) for v in me.vertices]
        tris = [tuple(p.vertices) for p in me.polygons]
        bpy.data.objects.remove(ob)
        bpy.data.curves.remove(cu)
        bpy.data.meshes.remove(me)
        x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
        y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
        bm = self.bm
        vs = [
            bm.verts.new(((x - (x0 + x1) / 2) * width / (x1 - x0), (y - (y0 + y1) / 2) * height / (y1 - y0), 0.0))
            for x, y, _ in pts
        ]
        faces = [bm.faces.new([vs[i] for i in t]) for t in tris]
        res_ext = bmesh.ops.extrude_face_region(bm, geom=faces)
        top = [e for e in res_ext["geom"] if isinstance(e, bmesh.types.BMVert)]
        bmesh.ops.translate(bm, vec=(0.0, 0.0, depth), verts=top)
        return self._add(vs + top, mat, matrix, smooth=False)

    def aim(self, a, b, r1, r2, mat=0, sides=4, smooth=False):
        """Frustum from point a (radius r1) to point b (radius r2)."""
        a, b = Vector(a), Vector(b)
        d = b - a
        rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
        m = Matrix.Translation((a + b) / 2) @ rot
        res = bmesh.ops.create_cone(
            self.bm,
            cap_ends=True,
            cap_tris=False,
            segments=sides,
            radius1=r1,
            radius2=r2,
            depth=d.length,
        )
        return self._add(res["verts"], mat, m, smooth=smooth)

    def finish(self, name, sharp_deg=50.0, flat_area=None, fan=False):  # fan="canon": repeatable start
        """Triangulate n-gons, shade smooth with sharp edges only where real (dihedral above
        `sharp_deg`, or next to a large flat face so bevels do not smear its normals), then hand
        over to :func:`finish_mesh` (normals, box UVs, material slots). `flat_area` (units squared)
        defaults to 0.0228 m squared through the project scale."""
        bm = self.bm
        flat_area = units.m(0.151) ** 2 if flat_area is None else flat_area
        big = [f for f in bm.faces if len(f.verts) > 4]
        if big and fan:  # repeatable triangulation (bmesh's own varies run to run on ties)
            for f in big:
                vs, mi, sm = list(f.verts), f.material_index, f.smooth
                if fan == "canon":  # start the fan at the lowest corner: bmesh's loop order is not
                    # repeatable for the same primitive between runs, the geometry is
                    k = min(range(len(vs)), key=lambda i: tuple(round(c, 4) for c in vs[i].co))
                    vs = vs[k:] + vs[:k]
                bm.faces.remove(f)
                for i in range(1, len(vs) - 1):
                    t = bm.faces.new((vs[0], vs[i], vs[i + 1]))
                    t.material_index, t.smooth = mi, sm
        elif big:
            bmesh.ops.triangulate(bm, faces=big, quad_method="BEAUTY", ngon_method="EAR_CLIP")
        lim = math.radians(sharp_deg)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for e in bm.edges:
            if len(e.link_faces) != 2:
                continue
            a, b = e.link_faces
            ang = e.calc_face_angle(0.0)
            if not (a.smooth and b.smooth):
                e.smooth = False
            elif ang > lim or (ang > 0.07 and (a.calc_area() > flat_area or b.calc_area() > flat_area)):
                e.smooth = False
        return finish_mesh(name, bm, self.keys, self.tile_sizes)


def _xf(center, rot):
    m = Matrix.Translation(center)
    if isinstance(rot, Matrix):  # a ready rotation matrix (3x3 or 4x4)
        return m @ rot.to_4x4()
    if rot is not None:
        m = m @ Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y")
        m = m @ Matrix.Rotation(rot[0], 4, "X")
    return m


def seat_on_back(obj):
    """Pivot for wall-mounted props: bake the transform, centre X, put the back face (min Y) at
    Y = 0 so the body extends toward +Y and the visible front faces +Y, and the lowest point at Z = 0. Generators that want a back-face-centre pivot centre
    Z themselves afterwards."""
    me = obj.data
    me.transform(obj.matrix_world)
    obj.matrix_world = Matrix.Identity(4)
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    me.transform(Matrix.Translation((-(min(xs) + max(xs)) / 2, -min(ys), -min(zs))))
    me.update()
    return obj


def ngon_count(obj):
    """Faces with more than 4 vertices (must be 0 for the export)."""
    return sum(1 for p in obj.data.polygons if len(p.vertices) > 4)


def rr_loop(w, h, rc, y=0.0, cx=0.0, cz=0.0, k=4):
    """Rounded-rectangle loop in the XZ plane at depth y (w x h, corner radius rc, k points per
    corner), clockwise from the top-left corner: 4k points, ready for Parts.loft. The corner radius
    keeps at least 1.1 mm (in units through the project scale) of straight edge."""
    eps = units.m(0.0011)
    rc = max(eps, min(rc, w / 2 - eps, h / 2 - eps))
    pts = []
    for sx, sz, a0 in ((-1, 1, 180), (1, 1, 90), (1, -1, 0), (-1, -1, -90)):
        for i in range(k):
            a = math.radians(a0 + (-90.0) * i / (k - 1))
            pts.append(
                (cx + sx * (w / 2 - rc) + rc * math.cos(a), y, cz + sz * (h / 2 - rc) + rc * math.sin(a))
            )
    return pts
