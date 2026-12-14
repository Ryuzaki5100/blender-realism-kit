"""checks_scene: the machine gates that need Blender (meshes, pixels, lights, FBX). Headless.

Each function returns a :class:`realism_kit.checks.Check`. They take already-loaded things (objects,
a spec dict, a directory of maps) so tests and scripts can call them directly; ``rk check`` wires
them to an element directory (see :mod:`realism_kit.cli`).

Thresholds are keyword arguments with the defaults named in :mod:`realism_kit.checks`.
"""

# ruff: noqa: E501
import fnmatch
import glob
import os
import runpy

import bmesh
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

from . import bake, checks, geometry, measure, photometry, render, units
from .checks import FAIL, PASS, SKIP, WARN, Check

NAME_RE = r"^[A-Za-z][A-Za-z0-9_]*$"
DEFAULT_NAME_RE = r"^(Cube|Plane|Sphere|Cylinder|Cone|Torus|Circle|Grid|Monkey|Empty|Mesh|Object|Text)(\.\d+)?$"
SCALE_TOL = 1e-4
CONTACT_M = 0.001  # parts closer than 1 mm count as touching
NORMAL_MEAN_XY = 0.04  # flat-normal mean must be this close to 0.5 in R and G
NORMAL_MEAN_Z_MIN = 0.85
NORMAL_LEN = (0.9, 1.1)
GREY_CHANNEL_DIFF = 0.02  # roughness / metalness maps are single-valued: R = G = B within this
VALUE_TOL = 0.05  # roughness / metalness mean outside the spec range by at most this (0..1)
ALBEDO_TOL = 0.03  # linear, absolute, applied to both ends of a spec albedo range
ALBEDO_SINGLE_REL = 0.20  # a single spec albedo value: relative tolerance (floor ALBEDO_TOL)
PHYSICAL_ALBEDO = (0.01, 0.97)  # p1 and p99 of the colour map's linear luminance must lie inside
NORMAL_CORR_MIN = 0.2  # |correlation| needed to call the green-channel direction
LUMA_BAND = (0.03, 0.92)  # mean luma of a render (display values 0..1)
CLIPPED_MAX = 0.25  # fraction of pixels at luma >= 0.99 before a frame is "blown"
FLAT_STD_MIN = 0.005


# ---- shared pixel helpers ----------------------------------------------------------------------
def load_rgb(path):
    """float32 array (h, w, 3), PNG values 0..1 as stored (no colour management), rows bottom-up."""
    return bake._load(path)


def srgb_to_linear(a):
    a = np.asarray(a, dtype=np.float64)
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def luma(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def png_size(path):
    """(width, height) from the PNG header without decoding; None when it is not a PNG."""
    with open(path, "rb") as fh:
        head = fh.read(24)
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def seam_stats(a, axes="xy"):
    """Offset test for tiling. Roll the image by half in both axes so the wrap-around seam lands in
    the middle, then compare the mean absolute difference across the two seam lines (``seam``) with
    the mean absolute difference between any two neighbouring rows / columns (``baseline``).
    A periodic texture has ``ratio`` near 1; a texture that does not wrap has a larger one.
    ``axes``: ``"xy"`` (default), ``"y"`` or ``"x"`` to test one wrap only."""
    a = np.asarray(a, dtype=np.float64)
    h, w = a.shape[:2]
    r = np.roll(a, (h // 2, w // 2), axis=(0, 1))
    sy, sx = np.abs(r[h // 2] - r[h // 2 - 1]).mean(), np.abs(r[:, w // 2] - r[:, w // 2 - 1]).mean()
    by, bx = np.abs(np.diff(r, axis=0)).mean(), np.abs(np.diff(r, axis=1)).mean()
    if axes == "y":  # only the top / bottom wrap (the left / right wrap carries a designed seam)
        seam, base = sy, by
    elif axes == "x":
        seam, base = sx, bx
    else:
        seam, base = (sy + sx) / 2, (by + bx) / 2
    return {"seam": float(seam), "baseline": float(base), "ratio": float(seam / max(base, 1e-4))}


def normal_green_direction(normal, height):
    """Which way a normal map's green channel points, judged against a height map of the same
    surface. Returns ``"opengl"`` (+Y up: green rises where the surface falls toward +Y), ``"directx"``
    or ``None`` when the correlation is too weak to tell. ``normal`` is (h, w, 3) 0..1, ``height``
    (h, w) or (h, w, 3); array rows increase upward (Blender's pixel order)."""
    g = np.asarray(normal, dtype=np.float64)[..., 1] - 0.5
    hgt = np.asarray(height, dtype=np.float64)
    if hgt.ndim == 3:
        hgt = hgt.mean(axis=2)
    # periodic gradient along +Y (rows): for a height field n_y ~ -dh/dy
    dy = (np.roll(hgt, -1, axis=0) - np.roll(hgt, 1, axis=0)) / 2.0
    if g.std() < 1e-6 or dy.std() < 1e-6:
        return None
    corr = float(np.corrcoef(g.ravel(), dy.ravel())[0, 1])
    if corr <= -NORMAL_CORR_MIN:
        return "opengl"
    if corr >= NORMAL_CORR_MIN:
        return "directx"
    return None


# ---- scene gathering ---------------------------------------------------------------------------
def load_objects(element, blend=None, script=None):
    """Mesh objects to check: from ``blend`` (a .blend file), else by running the element's build
    script (``script``, default the first ``build_*.py``) in a clean scene. Returns
    ``(objects, source)``; with neither, the list is empty (the factory-startup cube is not an
    element, so the current scene is not used)."""
    if blend:
        bpy.ops.wm.open_mainfile(filepath=blend)
        source = blend
    else:
        script = script or (element.build_scripts() or [None])[0]
        if not script:
            return [], "nothing to load (no build_*.py, no --blend)"
        geometry.new_scene()
        runpy.run_path(script, run_name="__main__")
        source = script
    return [o for o in bpy.context.scene.objects if o.type == "MESH"], source


# ---- mesh ----------------------------------------------------------------------------------------
def _evaluated_bmesh(obj):
    deps = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(deps)
    me = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    ev.to_mesh_clear()
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    return bm


def _shells(bm):
    """Lists of faces that share edges (connected shells)."""
    seen, out = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        stack, shell = [f], []
        seen.add(f.index)
        while stack:
            cur = stack.pop()
            shell.append(cur)
            for e in cur.edges:
                for nb in e.link_faces:
                    if nb.index not in seen:
                        seen.add(nb.index)
                        stack.append(nb)
        out.append(shell)
    return out


def _signed_volume(shell, mw):
    vol = 0.0
    for f in shell:
        vs = [mw @ v.co for v in f.verts]
        for i in range(1, len(vs) - 1):
            vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
    return vol


def _shell_closed(shell):
    return all(len(e.link_faces) == 2 for f in shell for e in f.edges)


class _Island:
    """One connected shell in world space: vertices, BVH tree and bounding box."""

    def __init__(self, obj, shell, mw):
        self.obj = obj
        coords = {}
        for f in shell:
            for v in f.verts:
                coords[v.index] = mw @ v.co
        order = sorted(coords)
        remap = {i: n for n, i in enumerate(order)}
        self.co = [coords[i] for i in order]
        polys = [tuple(remap[v.index] for v in f.verts) for f in shell]
        self.bvh = BVHTree.FromPolygons([tuple(c) for c in self.co], polys)
        arr = np.array([tuple(c) for c in self.co])
        self.lo, self.hi = arr.min(axis=0), arr.max(axis=0)


def _touching(a, b, tol):
    if np.any(a.lo - tol > b.hi) or np.any(b.lo - tol > a.hi):
        return False
    if a.bvh.overlap(b.bvh):
        return True
    for src, dst in ((a, b), (b, a)):
        stride = max(1, len(src.co) // 2000)
        for co in src.co[::stride]:
            hit = dst.bvh.find_nearest(co)
            if hit[0] is not None and hit[3] <= tol:
                return True
    return False


def check_mesh(
    objs,
    spec=None,
    profile=None,
    tolerance=checks.DIM_TOLERANCE,
    expect=None,
    allow_open=(),
    allow_floating=False,
    contact_m=CONTACT_M,
    name_pattern=NAME_RE,
):
    """Mesh gate of stage 3.

    * ``size``: the world bounding box in metres against the spec dimensions that name an axis
      (``checks.DIM_AXES``; ``expect`` overrides), relative ``tolerance`` (default 2 percent);
    * ``scale applied``: world scale of every object is 1 within 1e-4 and not negative;
    * ``manifold``: every edge has two faces (``spec.kind == "surface"`` and ``allow_open`` objects
      may have open boundaries but no edge with three or more faces, and no loose edges);
    * ``normals``: every closed shell has positive signed volume (faces point outward);
    * ``loose``: no vertex or edge without a face (wire geometry);
    * ``floating``: all parts form one touching group (surfaces closer than ``contact_m`` metres or
      interpenetrating); ``allow_floating`` turns the failure into a note;
    * ``names``: unique, match ``name_pattern``, no Blender default names or ``.001`` suffixes;
    * ``triangles``: per mesh against the engine profile's ``maxTrianglesPerMesh`` (null = a warning:
      unconfirmed) and the total against ``spec.budget.maxTris``; n-gons are reported as a warning.
    """
    import re

    c = Check("mesh")
    meshes = [o for o in objs if o.type == "MESH"]
    if not meshes:
        c.add("objects", FAIL, "no mesh objects to check")
        return c
    bpy.context.view_layer.update()
    surface = ((spec or {}).get("kind") == "surface")

    # size
    expectations, unmatched = checks.dimension_expectations(spec, expect)
    box = measure.bbox(meshes)
    size = box["size_m"]
    pick = {"x": size[0], "y": size[1], "z": size[2], "smallest": min(size), "largest": max(size)}
    if not expectations:
        c.add("size", SKIP, "no spec dimension names an axis (%s); pass --expect" % (", ".join(unmatched) or "none listed"))
    for axis, (lo, hi, key) in expectations.items():
        got = pick[axis]
        ok = checks.within(got, lo, hi, tolerance)
        c.add(
            "size %s" % axis,
            PASS if ok else FAIL,
            "%.4f m vs spec %s %s m (tolerance %.0f%%)" % (got, key, lo if lo == hi else [lo, hi], tolerance * 100),
            value=round(got, 5),
            limit=[lo, hi],
        )

    # scale
    bad = []
    for o in meshes:
        s = o.matrix_world.to_scale()
        if any(abs(abs(v) - 1.0) > SCALE_TOL or v < 0 for v in s):
            bad.append("%s %s" % (o.name, tuple(round(v, 4) for v in s)))
    c.add("scale applied", FAIL if bad else PASS, "; ".join(bad[:6]) or "all scales are 1")

    # topology
    islands, open_msgs, bad_manifold, bad_normals, loose, ngons = [], [], [], [], [], 0
    for o in meshes:
        bm = _evaluated_bmesh(o)
        mw = o.matrix_world
        lenient = surface or o.name in allow_open
        wire = sum(1 for e in bm.edges if not e.link_faces)
        over = sum(1 for e in bm.edges if len(e.link_faces) > 2)
        boundary = sum(1 for e in bm.edges if len(e.link_faces) == 1)
        loose_v = sum(1 for v in bm.verts if not v.link_edges)
        if wire or loose_v:
            loose.append("%s: %d loose vertices, %d loose edges" % (o.name, loose_v, wire))
        if over or (boundary and not lenient):
            bad_manifold.append("%s: %d boundary edges, %d edges with 3+ faces" % (o.name, boundary, over))
        elif boundary:
            open_msgs.append("%s: %d boundary edges allowed" % (o.name, boundary))
        ngons += sum(1 for f in bm.faces if len(f.verts) > 4)
        for shell in _shells(bm):
            if _shell_closed(shell):
                vol = _signed_volume(shell, mw)
                if vol < -1e-12:
                    bad_normals.append("%s: a closed shell has inward faces (volume %.3g)" % (o.name, vol))
            islands.append(_Island(o, shell, mw))
        bm.free()
    c.add("manifold", FAIL if bad_manifold else PASS, "; ".join(bad_manifold[:6]) or "; ".join(open_msgs) or "all edges have two faces")
    c.add("normals", FAIL if bad_normals else PASS, "; ".join(bad_normals[:6]) or "closed shells point outward")
    c.add("loose geometry", FAIL if loose else PASS, "; ".join(loose[:6]) or "no loose vertices or edges")

    # floating parts
    if len(islands) <= 1:
        c.add("floating parts", PASS, "one part")
    else:
        tol = units.m(contact_m)
        parent = list(range(len(islands)))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        for i in range(len(islands)):
            for j in range(i + 1, len(islands)):
                if find(i) != find(j) and _touching(islands[i], islands[j], tol):
                    parent[find(i)] = find(j)
        groups = {}
        for i, isl in enumerate(islands):
            groups.setdefault(find(i), []).append(isl.obj.name)
        if len(groups) == 1:
            c.add("floating parts", PASS, "%d parts, all touching" % len(islands))
        else:
            names = ["{%s}" % ",".join(sorted(set(v))[:4]) for v in groups.values()]
            c.add(
                "floating parts",
                WARN if allow_floating else FAIL,
                "%d groups that do not touch (within %g m): %s" % (len(groups), contact_m, " ".join(names[:6])),
                value=len(groups),
            )

    # names
    names = [o.name for o in meshes]
    problems = []
    for n in names:
        if not re.match(name_pattern, n):
            problems.append("%s does not match %s" % (n, name_pattern))
        elif re.match(DEFAULT_NAME_RE, n):
            problems.append("%s is a Blender default name" % n)
    if len(set(names)) != len(names):
        problems.append("duplicate names")
    c.add("names", FAIL if problems else PASS, "; ".join(problems[:6]) or "%d unique names" % len(names))

    # triangles
    per = {o.name: geometry.tri_count([o]) for o in meshes}
    total = sum(per.values())
    limit = ((profile or {}).get("textures") or {}).get("maxTrianglesPerMesh")
    worst = max(per.items(), key=lambda kv: kv[1])
    if limit is None:
        c.add("triangles per mesh", WARN, "engine limit unconfirmed (profile maxTrianglesPerMesh is null); most is %s with %d" % worst, value=worst[1])
    else:
        c.add("triangles per mesh", PASS if worst[1] <= limit else FAIL, "most is %s with %d" % worst, value=worst[1], limit=limit)
    budget = checks.spec_number_range(((spec or {}).get("budget") or {}).get("maxTris"))
    if budget:
        c.add("triangle budget", PASS if total <= budget[1] else FAIL, "%d tris in total" % total, value=total, limit=budget[1])
    else:
        c.add("triangle budget", SKIP, "spec.budget.maxTris is not set; %d tris in total" % total, value=total)
    c.add("n-gons", WARN if ngons else PASS, "%d faces with more than 4 vertices" % ngons if ngons else "none")
    return c


# ---- maps ----------------------------------------------------------------------------------------
DEFAULT_NAMING = {
    "template": "{stem}_{suffix}.png",
    "suffixes": {"color": "color", "normal": "normal", "rough": "rough", "metal": "metal"},
}
KIND_LABEL = {"color": "colour", "normal": "normal", "rough": "roughness", "metal": "metalness"}


def find_map(map_dir, stem, kind, profile=None):
    """Path of the ``kind`` map: the profile's naming with ``stem``; else the single ``*_<suffix>.png``
    in the directory. None when absent."""
    naming = ((profile or {}).get("textures") or {}).get("naming") or DEFAULT_NAMING
    suffix = naming["suffixes"].get(kind, kind)
    path = os.path.join(map_dir, naming["template"].format(stem=stem, suffix=suffix))
    if os.path.isfile(path):
        return path
    found = glob.glob(os.path.join(map_dir, "*_%s.png" % suffix))
    return found[0] if len(found) == 1 else None


def check_maps(
    map_dir,
    spec,
    profile=None,
    stem=None,
    kinds=None,
    size=None,
    tiling=None,
    height=None,
    seam_ratio_max=checks.SEAM_RATIO_MAX,
    seam_abs_ok=checks.SEAM_ABS_OK,
    min_density=None,
    tile_m=None,
    seam_axes="xy",
):
    """Texture gate of stages 4 and 9, on the PNGs in ``map_dir``.

    A PNG does not record Blender's colour space, so colour versus non-colour is judged by content:
    the colour map is read as sRGB and linearised; roughness and metalness maps must be single-valued
    (R = G = B within 0.02); the normal map must decode to unit vectors with the blue channel
    dominant. Checks per map: exists, same size as the others (and ``size`` / ``spec.budget.textureSize``,
    and the profile ceiling when known), power of two (warning). Colour: mean linear albedo inside the
    spec range (``ALBEDO_TOL`` 0.03 each end; a single value gets 20 percent), 1st and 99th percentile
    of linear luminance inside 0.01..0.97. Roughness / metalness: mean inside the spec range
    (+-0.05). Normal: mean (R, G) within 0.04 of 0.5 and mean B >= 0.85 (a flat normal is
    (0.5, 0.5, 1.0)), mean vector length 0.9..1.1, and the green-channel convention against the
    profile when a ``height`` map is available (without one: a warning, the kit's bake writes OpenGL).
    Tiling (``spec.kind == "surface"`` unless ``tiling`` says otherwise): the offset seam test
    (:func:`seam_stats`) on colour, normal and roughness: ``ratio <= seam_ratio_max`` (2.0) or
    ``seam <= seam_abs_ok`` (0.004). ``seam_axes="y"`` is for a surface with a DESIGNED vertical seam on
    the left / right wrap (a wallpaper roll edge on the tile edge): the gate then applies to the
    top / bottom wrap only, and the left / right wrap is reported as a warning with its numbers, so it
    is never silently skipped (judge it in the tiled preview)."""
    c = Check("maps")
    spec = spec or {}
    stem = stem or spec.get("element")
    kinds = list(kinds or ((profile or {}).get("textures") or {}).get("maps") or DEFAULT_NAMING["suffixes"])
    if tiling is None:
        tiling = spec.get("kind") == "surface"
    arrays, sizes = {}, {}
    for kind in kinds:
        path = find_map(map_dir, stem, kind, profile)
        if not path:
            c.add("%s map" % kind, FAIL, "no %s map for stem %r in %s" % (kind, stem, map_dir))
            continue
        arr = load_rgb(path)
        arrays[kind] = arr
        sizes[kind] = (arr.shape[1], arr.shape[0])
        c.add("%s map" % kind, PASS, os.path.basename(path), value=list(sizes[kind]))
    if not arrays:
        return c

    # sizes
    uniq = sorted(set(sizes.values()))
    c.add("same size", PASS if len(uniq) == 1 else FAIL, "all maps %dx%d" % uniq[0] if len(uniq) == 1 else "sizes differ: %s" % sizes)
    w, h = uniq[0]
    want = size or (checks.spec_number_range(((spec.get("budget") or {}).get("textureSize"))) or (None,))[0]
    if want:
        c.add("expected size", PASS if (w, h) == (int(want), int(want)) else FAIL, "%dx%d, expected %d" % (w, h, want), value=w, limit=int(want))
    ceiling = ((profile or {}).get("textures") or {}).get("maxTextureSize")
    if ceiling is None:
        c.add("engine size ceiling", WARN, "profile maxTextureSize is unconfirmed (null)")
    else:
        c.add("engine size ceiling", PASS if max(w, h) <= ceiling else FAIL, "%d vs ceiling %d" % (max(w, h), ceiling), value=max(w, h), limit=ceiling)
    pow2 = all(v & (v - 1) == 0 for v in (w, h))
    c.add("power of two", PASS if pow2 else WARN, "%dx%d" % (w, h))
    if tile_m:
        density = w / float(tile_m)
        ok = min_density is None or density >= min_density
        c.add("texel density", PASS if ok else FAIL, "%.0f px per metre of a %.3f m tile" % (density, tile_m), value=round(density, 1), limit=min_density)

    # colour
    if "color" in arrays:
        lin = srgb_to_linear(arrays["color"])
        mean = lin.mean(axis=(0, 1))
        rng = checks.spec_albedo_range(spec)
        if rng is None:
            c.add("albedo vs spec", SKIP, "spec.albedo has no numeric value")
        else:
            lo, hi = rng
            if lo == hi:
                slack = [max(ALBEDO_TOL, ALBEDO_SINGLE_REL * v) for v in lo]
            else:
                slack = [ALBEDO_TOL] * 3
            bad = [i for i in range(3) if not (lo[i] - slack[i] <= mean[i] <= hi[i] + slack[i])]
            c.add(
                "albedo vs spec",
                FAIL if bad else PASS,
                "mean linear (%.3f, %.3f, %.3f) vs spec %s" % (*mean, [list(lo), list(hi)] if lo != hi else list(lo)),
                value=[round(float(v), 4) for v in mean],
                limit=[list(lo), list(hi)],
            )
        y = luma(lin)
        p1, p99 = float(np.percentile(y, 1)), float(np.percentile(y, 99))
        ok = PHYSICAL_ALBEDO[0] <= p1 and p99 <= PHYSICAL_ALBEDO[1]
        c.add("albedo physical bounds", PASS if ok else FAIL, "linear luminance p1 %.3f, p99 %.3f" % (p1, p99), limit=list(PHYSICAL_ALBEDO))

    # roughness, metalness
    for kind, key in (("rough", "roughness"), ("metal", "metalness")):
        if kind not in arrays:
            continue
        a = arrays[kind]
        grey = float(max(np.abs(a[..., 0] - a[..., 1]).mean(), np.abs(a[..., 1] - a[..., 2]).mean()))
        c.add("%s is single-valued" % KIND_LABEL[kind], PASS if grey <= GREY_CHANNEL_DIFF else FAIL, "channel difference %.4f" % grey, value=round(grey, 5), limit=GREY_CHANNEL_DIFF)
        mean = float(a[..., 0].mean())
        rng = checks.spec_number_range(spec.get(key))
        if rng is None:
            c.add("%s vs spec" % KIND_LABEL[kind], SKIP, "spec.%s has no numeric value" % key)
        else:
            ok = rng[0] - VALUE_TOL <= mean <= rng[1] + VALUE_TOL
            c.add("%s vs spec" % KIND_LABEL[kind], PASS if ok else FAIL, "mean %.3f vs spec %s (+-%.2f)" % (mean, list(rng), VALUE_TOL), value=round(mean, 4), limit=list(rng))
        if kind == "rough" and float(a[..., 0].std()) < 0.002:
            c.add("roughness varies", WARN, "the roughness map is flat (std %.4f)" % float(a[..., 0].std()))

    # normal
    if "normal" in arrays:
        a = arrays["normal"]
        m = a.mean(axis=(0, 1))
        ok = abs(m[0] - 0.5) <= NORMAL_MEAN_XY and abs(m[1] - 0.5) <= NORMAL_MEAN_XY and m[2] >= NORMAL_MEAN_Z_MIN
        c.add("normal mean", PASS if ok else FAIL, "(%.3f, %.3f, %.3f), flat is (0.5, 0.5, 1.0)" % tuple(m), value=[round(float(v), 4) for v in m])
        n = a * 2.0 - 1.0
        mean_len = float(np.sqrt((n**2).sum(axis=2)).mean())
        c.add("normal length", PASS if NORMAL_LEN[0] <= mean_len <= NORMAL_LEN[1] else FAIL, "mean vector length %.3f" % mean_len, value=round(mean_len, 4), limit=list(NORMAL_LEN))
        convention = ((profile or {}).get("textures") or {}).get("normalConvention") or ""
        want_gl = "opengl" in convention.lower()
        want_dx = "directx" in convention.lower()
        hmap = None
        if height and os.path.isfile(height):
            hmap = load_rgb(height)
        if hmap is None:
            c.add(
                "normal convention",
                WARN if (want_gl or want_dx) else SKIP,
                "profile says %r; the green channel direction cannot be read without a height map (pass --height)" % convention
                if convention
                else "no profile convention to compare with",
            )
        else:
            got = normal_green_direction(a, hmap)
            want = "opengl" if want_gl else "directx" if want_dx else None
            if got is None:
                c.add("normal convention", WARN, "height map and normal map are too weakly related to tell the green direction")
            elif want is None:
                c.add("normal convention", WARN, "map is %s; profile names no convention" % got)
            else:
                c.add("normal convention", PASS if got == want else FAIL, "green channel is %s, profile wants %s" % (got, want))

    # tiling
    if tiling:
        for kind in ("color", "normal", "rough"):
            if kind not in arrays:
                continue
            s = seam_stats(arrays[kind], seam_axes)
            ok = s["ratio"] <= seam_ratio_max or s["seam"] <= seam_abs_ok
            suffix = " (top/bottom wrap)" if seam_axes == "y" else ""
            c.add(
                "%s tiles seamlessly%s" % (KIND_LABEL[kind], suffix),
                PASS if ok else FAIL,
                "seam %.4f, neighbour %.4f, ratio %.2f (limit ratio %.2f or seam %.4f)" % (s["seam"], s["baseline"], s["ratio"], seam_ratio_max, seam_abs_ok),
                value=round(s["ratio"], 3),
                limit=seam_ratio_max,
            )
            if seam_axes == "y":
                sx = seam_stats(arrays[kind], "x")
                c.add(
                    "%s left/right wrap (designed seam)" % KIND_LABEL[kind],
                    WARN,
                    "seam %.4f, neighbour %.4f, ratio %.2f: a roll seam is drawn ON the tile edge on purpose; look at the tiled preview" % (sx["seam"], sx["baseline"], sx["ratio"]),
                    value=round(sx["ratio"], 3),
                )
    else:
        c.add("tiles seamlessly", SKIP, "element is not a tiling surface")
    return c


# ---- lights --------------------------------------------------------------------------------------
def scene_light_sources(ignore=("sample_*",)):
    """Light objects of the current scene as source dicts for :func:`check_lights`. ``kelvin`` /
    ``lumens`` come from the custom properties of the same names when the build script set them, else
    only ``rgb`` and ``lumens_from_power`` are filled."""
    out = []
    for o in bpy.context.scene.objects:
        if o.type != "LIGHT" or any(fnmatch.fnmatch(o.name, pat) for pat in ignore):
            continue
        d = o.data
        src = {
            "id": o.name,
            "rgb": [round(float(v), 4) for v in d.color],
            "lumens_from_power": round(photometry.scene_watts_to_lumens(d.energy, units.metres_per_unit()), 2),
        }
        if "kelvin" in o:
            src["kelvin"] = float(o["kelvin"])
        if "lumens" in o:
            src["lumens"] = float(o["lumens"])
        out.append(src)
    return out


def check_lights(
    spec,
    sources,
    kelvin_tol=checks.LIGHT_KELVIN_TOL,
    lumens_tol=checks.LIGHT_LUMENS_TOL,
    rgb_tol=checks.LIGHT_RGB_TOL,
):
    """Stage 5 gate. ``sources``: dicts with ``id`` and any of ``kelvin``, ``lumens`` (declared, from
    ``lighting.json`` or a light's custom properties), ``rgb`` (the light colour, linear) and
    ``lumens_from_power`` (from the light's watts through ``photometry``).

    Each source is held to ``spec.light``: declared Kelvin within 1 percent, declared lumens within 5
    percent, light colour within 0.02 per channel of ``render.kelvin_to_rgb(spec kelvin)``, power
    converted by ``photometry.LUMENS_PER_WATT`` within 5 percent of the spec lumens. A source with
    no spec row, or a spec value that is null, is reported (fail / skip). ``exposure`` keys on a
    source are a failure (exposure is set once for the scene)."""
    c = Check("lights")
    light = (spec or {}).get("light") or {}
    want_k = checks.spec_number_range(light.get("kelvin"))
    want_lm = checks.spec_number_range(light.get("lumens"))
    if not sources:
        c.add("sources", SKIP, "no light sources found (lighting.json or scene lights)")
        return c
    if not light:
        for s in sources:
            c.add("source %s" % s.get("id", "?"), FAIL, "light source with no spec.light row")
        return c
    for s in sources:
        sid = s.get("id", "?")
        if any(k in s for k in ("exposure", "ev", "exposureEV")):
            c.add("%s exposure" % sid, FAIL, "exposure is set once for the scene, not per source")
        if "kelvin" in s:
            if want_k is None:
                c.add("%s kelvin" % sid, SKIP, "spec.light.kelvin is null")
            else:
                ok = checks.within(float(s["kelvin"]), want_k[0], want_k[1], kelvin_tol)
                c.add("%s kelvin" % sid, PASS if ok else FAIL, "%g K vs spec %s K" % (s["kelvin"], list(want_k)), value=s["kelvin"], limit=list(want_k))
        if "rgb" in s and want_k is not None:
            ref = render.kelvin_to_rgb(sum(want_k) / 2.0)
            worst = max(abs(a - b) for a, b in zip(s["rgb"], ref))
            slack = rgb_tol + (0.0 if want_k[0] == want_k[1] else abs(
                max(abs(a - b) for a, b in zip(render.kelvin_to_rgb(want_k[0]), render.kelvin_to_rgb(want_k[1])))
            ))
            c.add("%s colour" % sid, PASS if worst <= slack else FAIL, "light colour %s vs kelvin_to_rgb(%g) %s, worst channel %.3f" % (s["rgb"], sum(want_k) / 2.0, [round(v, 3) for v in ref], worst), value=round(worst, 4), limit=round(slack, 4))
        if "lumens" in s:
            if want_lm is None:
                c.add("%s lumens" % sid, SKIP, "spec.light.lumens is null")
            else:
                ok = checks.within(float(s["lumens"]), want_lm[0], want_lm[1], lumens_tol)
                c.add("%s lumens" % sid, PASS if ok else FAIL, "%g lm vs spec %s lm" % (s["lumens"], list(want_lm)), value=s["lumens"], limit=list(want_lm))
        elif "lumens_from_power" in s and want_lm is not None:
            ok = checks.within(float(s["lumens_from_power"]), want_lm[0], want_lm[1], lumens_tol)
            c.add("%s power" % sid, PASS if ok else FAIL, "%.0f lm from the light's watts (%g lm per W) vs spec %s lm" % (s["lumens_from_power"], photometry.LUMENS_PER_WATT, list(want_lm)), value=s["lumens_from_power"], limit=list(want_lm))
        if not any(k in s for k in ("kelvin", "rgb", "lumens", "lumens_from_power")):
            c.add("%s values" % sid, FAIL, "the source declares no kelvin, lumens or colour")
    return c


def lighting_json_sources(path):
    """Sources of a ``lighting.json``: its ``sources`` list (``id``, ``kelvin``, ``lumens``, ...).
    Returns ``(sources, notes)``; ``notes`` lists a missing or per-shot exposure."""
    import json

    with open(path) as fh:
        doc = json.load(fh)
    notes = []
    if not any(k in doc for k in ("exposureEV", "exposure_ev", "exposure")):
        notes.append("lighting.json has no exposure value (set it once for the scene)")
    return list(doc.get("sources", [])), notes


# ---- images --------------------------------------------------------------------------------------
def discover_images(element, images_dir=None):
    """``(entries, source)``: ``entries`` is a list of ``{"id", "kind", "path"}``. Order of search:
    ``images_dir`` (every PNG), ``{dir}/render-index.json``, ``{work}/renders/index.json``, the
    ``manifest.json`` of every folder under ``{work}/renders``, every PNG under ``{work}/renders``."""
    import json

    def entry_path(base_dirs, rel):
        for b in base_dirs:
            p = rel if os.path.isabs(rel) else os.path.join(b, rel)
            if os.path.isfile(p):
                return p
        return os.path.join(base_dirs[0], rel)

    if images_dir:
        files = sorted(glob.glob(os.path.join(images_dir, "**", "*.png"), recursive=True))
        return [{"id": os.path.splitext(os.path.basename(f))[0], "kind": "render", "path": f} for f in files], images_dir
    renders = os.path.join(element.work, "renders")
    for idx in (element.path("render-index.json"), os.path.join(renders, "index.json")):
        if os.path.isfile(idx):
            with open(idx) as fh:
                doc = json.load(fh)
            shots = doc.get("shots", doc if isinstance(doc, list) else [])
            bases = [os.path.dirname(idx), renders, element.dir]
            return [
                {"id": s.get("id", ""), "kind": s.get("kind", ""), "path": entry_path(bases, s.get("file", ""))}
                for s in shots
            ], idx
    manifests = sorted(glob.glob(os.path.join(renders, "**", "manifest.json"), recursive=True))
    entries = []
    for m in manifests:
        with open(m) as fh:
            doc = json.load(fh)
        for f in doc.get("files", []):
            entries.append(
                {
                    "id": "%s_%s_%gm" % (doc.get("name", "sample"), f.get("view", "view"), f.get("distance_m", 0)),
                    "kind": "render",
                    "path": os.path.join(os.path.dirname(m), f["path"]),
                }
            )
    if entries:
        return entries, "manifests under %s" % renders
    files = sorted(glob.glob(os.path.join(renders, "**", "*.png"), recursive=True))
    return [{"id": os.path.splitext(os.path.basename(f))[0], "kind": "render", "path": f} for f in files], renders


def check_images(entries, approved_dir=None, min_width=checks.MIN_IMAGE_WIDTH, max_edge=checks.MAX_IMAGE_EDGE):
    """Stage 6 gate on image files. Per entry: file exists; long edge <= 2576 px; width >= 200 px
    (``min_width``); finite values; mean luma inside 0.03..0.92 (not black, not blown), at most 25
    percent of pixels at luma >= 0.99, not flat (std >= 0.005); labelled (non-empty ``id`` and
    ``kind``), ids unique. ``approved_dir``: every PNG there has a long edge <= 1024 px."""
    c = Check("images")
    if not entries and not (approved_dir and os.path.isdir(approved_dir)):
        c.add("images", SKIP, "no images found")
        return c
    ids = [e.get("id") for e in entries]
    if len(set(ids)) != len(ids):
        c.add("unique ids", FAIL, "image ids repeat: %s" % sorted({i for i in ids if ids.count(i) > 1})[:5])
    for e in entries:
        label = e.get("id") or os.path.basename(e["path"])
        name = "image %s" % label
        if not e.get("id") or not e.get("kind"):
            c.add(name + " label", FAIL, "needs an id and a kind (render, reference, engine_capture)")
        if not os.path.isfile(e["path"]):
            c.add(name, FAIL, "file missing: %s" % e["path"])
            continue
        size = png_size(e["path"])
        if size is None:
            c.add(name, FAIL, "not a PNG: %s" % e["path"])
            continue
        w, h = size
        problems = []
        if max(w, h) > max_edge:
            problems.append("long edge %d px exceeds %d" % (max(w, h), max_edge))
        if w < min_width:
            problems.append("width %d px is below %d" % (w, min_width))
        a = load_rgb(e["path"]).astype(np.float64)
        if not np.isfinite(a).all():
            problems.append("contains NaN or infinite values")
        else:
            y = luma(a)
            mean, std, clipped = float(y.mean()), float(y.std()), float((y >= 0.99).mean())
            if mean < LUMA_BAND[0]:
                problems.append("black frame (mean luma %.3f)" % mean)
            elif mean > LUMA_BAND[1]:
                problems.append("blown frame (mean luma %.3f)" % mean)
            if clipped > CLIPPED_MAX:
                problems.append("%.0f%% of pixels clipped to white" % (clipped * 100))
            if std < FLAT_STD_MIN:
                problems.append("flat image (std %.4f)" % std)
        c.add(name, FAIL if problems else PASS, "; ".join(problems) or "%dx%d, mean luma %.2f" % (w, h, mean), value=[w, h])
    if approved_dir and os.path.isdir(approved_dir):
        for f in sorted(glob.glob(os.path.join(approved_dir, "*.png"))):
            size = png_size(f)
            ok = size is not None and max(size) <= checks.APPROVED_MAX_EDGE
            c.add("approved %s" % os.path.basename(f), PASS if ok else FAIL, "long edge %s px, limit %d" % (max(size) if size else "?", checks.APPROVED_MAX_EDGE))
    return c


# ---- roundtrip -----------------------------------------------------------------------------------
def import_fbx(path, profile=None):
    """Import an FBX into a clean scene (importer axes from the profile) and return its meshes."""
    fbx = (profile or {}).get("fbx", {})
    geometry.new_scene()
    bpy.ops.import_scene.fbx(
        filepath=path,
        axis_forward=fbx.get("axisForward", "-Z"),
        axis_up=fbx.get("axisUp", "Y"),
        global_scale=1.0,
        use_custom_normals=True,
    )
    return [o for o in bpy.context.scene.objects if o.type == "MESH"]


def check_roundtrip(fbx, spec, profile=None, tolerance=checks.DIM_TOLERANCE, expect=None, pivot=True):
    """Stage 10 gate: re-import ``fbx`` and compare its size, in metres, with the spec.

    The importer reads one FBX unit as one centimetre scaled by the file's unit settings, so the
    imported size is converted back to project metres with ``metresPerUnit / global_scale`` (the same
    factor the exporter used, :func:`realism_kit.export.global_scale`); both the ``metres`` and the
    ``fixed`` scale mode of a profile come out right. Axis rules and the tolerance are those of
    :func:`check_mesh`. ``pivot``: when the profile pivot says "floor centre", the lowest point must
    be at Z = 0 and the footprint centred on the origin (within 1 mm and 1 percent of the size)."""
    from . import export

    c = Check("roundtrip")
    if not os.path.isfile(fbx):
        c.add("fbx", FAIL, "file missing: %s" % fbx)
        return c
    meshes = import_fbx(fbx, profile)
    if not meshes:
        c.add("fbx", FAIL, "the FBX contains no mesh")
        return c
    bpy.context.view_layer.update()
    factor = units.metres_per_unit() / export.global_scale(profile)
    lo, hi = geometry.bounds(meshes)
    size = [(hi[i] - lo[i]) * factor for i in range(3)]
    pick = {"x": size[0], "y": size[1], "z": size[2], "smallest": min(size), "largest": max(size)}
    expectations, unmatched = checks.dimension_expectations(spec, expect)
    if not expectations:
        c.add("size", SKIP, "no spec dimension names an axis (%s); pass --expect" % (", ".join(unmatched) or "none"))
    for axis, (e_lo, e_hi, key) in expectations.items():
        ok = checks.within(pick[axis], e_lo, e_hi, tolerance)
        c.add("size %s" % axis, PASS if ok else FAIL, "re-imported %.4f m vs spec %s %s m (scale factor %.4g)" % (pick[axis], key, e_lo if e_lo == e_hi else [e_lo, e_hi], factor), value=round(pick[axis], 5), limit=[e_lo, e_hi])
    if pivot and "floor centre" in str((profile or {}).get("pivot", "")):
        centre = [((hi[i] + lo[i]) / 2.0) * factor for i in (0, 1)]
        low = lo[2] * factor
        ok = abs(low) <= 0.001 and all(abs(v) <= max(0.01 * s, 0.001) for v, s in zip(centre, size[:2]))
        c.add("pivot", PASS if ok else FAIL, "lowest point %.4f m, footprint centre (%.4f, %.4f) m; profile: %s" % (low, centre[0], centre[1], profile["pivot"].split(";")[0]))
    tris = geometry.tri_count(meshes)
    c.add("triangles", PASS, "%d triangles after re-import" % tris, value=tris)
    return c


def export_for_roundtrip(objs, out_path, profile=None):
    """Export ``objs`` with the engine profile (used when ``rk check roundtrip`` has no FBX yet)."""
    from . import export

    return export.export_fbx(out_path, objs, engine=profile)

