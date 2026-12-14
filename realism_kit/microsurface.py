"""microsurface: model a tileable patch of real micro-geometry, bake it to maps, colour it separately.

A shader cannot make irregular loops, deep cavities or twisted yarn; a few thousand modelled loops
can. This module builds a **W x W metre patch** of high-poly geometry in Blender, renders it top-down
(orthographic, Cycles, emission only) into **structure maps**, and colours those maps in a separate
fast step. STRUCTURE (shape, depth, yarn) is baked once; COLOUR is a parameter that is re-applied in
seconds without remodelling or re-rendering.

    from realism_kit import microsurface as ms
    manifest = ms.build("recipe.json", "out/patch", res=1024)       # Blender, minutes at 1024 px
    ms.colorize("out/patch", "palette.json")                       # numpy only, seconds

    rk microsurface build recipe.json --out DIR [--res 1024] [--samples 48]
    rk microsurface colorize DIR --palette palette.json [--set key=value ...]
    rk microsurface describe

The recipe (JSON) and the palette (JSON) are documented by :func:`describe`. Any recipe number can be a
literal or ``{"$spec": "/dimensions/rowPitch/value", "pick": "mid"}``, a pointer into an element
``spec.json`` (``recipe["specFile"]``, relative to the recipe), so that every number traces to the spec.

Kinds. ``loop_pile`` (level-loop carpet, bouclé, terry: loops of twisted plies on wavy rows) is the
generator shipped. The bake and colour halves do not care how the geometry was made: a new kind is a
function ``(recipe, rng) -> Geometry`` registered in ``KINDS`` (woven cloth, fissured tile and
concrete are the intended next ones); ``bake_geometry`` renders any ``Geometry`` that tiles.

Maps (all written next to each other, stem ``<stem>_<name>.png``; array rows bottom-up, +Y up):

=========  =====  =======================================================================
height     16 b   z / ``height_range_m`` (see manifest); backing plane = 0
normal     8 b    tangent space, OpenGL (green = +Y up; DirectX: invert green, see ``flip_green``)
ao         8 b    ambient occlusion, 1 = open
cavity     8 b    curvature: 0.5 flat, > 0.5 convex (crests), < 0.5 concave, from the height map
rough      8 b    roughness from the recipe parameters, fibre fuzz and cavities
metal      8 b    constant 0 (the kit's engine profiles expect the map)
mask       8 b    ID map. R: ply random u (0..1; colour B where u < palette mix), G: crest (0 at the
                  backing, 1 at the top of each loop), B: random per loop (0..1)
lum        8 b    luminance-only albedo: neutral structure shading, yarn bright, backing dark
color      8 b    sRGB; written by ``colorize`` only
=========  =====  =======================================================================

Colour space: everything but ``color`` is data (no transform). ``color`` is sRGB 8-bit like the kit's
bakes.
"""

import json
import math
import os

import numpy as np

from . import pngio

SCHEMA_VERSION = 1

# ---- defaults: generic, not any one product. A project recipe overrides them from its spec. ---------
DEFAULT_RECIPE = {
    "kind": "loop_pile",
    "seed": 1,
    "rows": 16,  # tuft rows in the patch; W = rows * rowPitchM
    "stitches": 16,  # loops per row; stitch pitch = W / stitches
    "rowPitchM": 0.00254,
    "pileHeightM": [0.0021, 0.0028],  # tallest point of a loop above the backing: uniform in range
    "heightJitter": 0.12,  # extra relative per-loop spread (sigma)
    "yarn": {
        "diameterM": 0.0014,
        "plies": 3,
        "twistTurnsPerM": 330.0,
        "fibreRadiusM": 0.00003,
        "plySeparation": 1.0,  # helix radius factor: < 1 nests the plies (weaker twist ridges)
        "segmentsPerLoop": 0,  # colour segments per ply along a loop (0 = one colour per ply)
    },
    "loop": {
        "lengthFactor": [0.9, 1.05],  # crown FOOTPRINT length (incl. the yarn) / stitch pitch
        "minCentreM": 0.0004,  # shortest centre-line arch (a pill when the yarn is as wide as the pitch)
        "wanderCycles": [14, 35],  # row-centre wander: whole cycles over the patch (wavelength 4-10 stitches at 140)
        "lean": [-0.55, 0.55],  # apex sideways shift / loop height
        "bow": 0.18,  # sideways bend of the plan shape / loop length (sigma)
        "rotationDeg": 22.0,  # plan rotation of the loop axis (sigma)
        "shape": [0.6, 1.1],  # apex exponent: < 1 boxy arch, > 1 pointed
        "rowWander": 0.10,  # row centre wander, fraction of row pitch (periodic)
        "stitchStagger": 0.5,  # per-row start offset, fraction of stitch pitch
        "positionJitter": 0.22,  # per-loop jitter along the row, fraction of stitch pitch
        "rowJitter": 0.06,  # per-loop jitter across the row, fraction of row pitch
        "embedM": 0.0004,  # legs start this far below the backing
    },
    "fuzz": {"randomColour": False, "perLoop": 0.6, "lengthM": [0.0003, 0.0009], "radiusM": 0.00002},
    "tube": {"samples": 24, "sides": 6},
    "ao": {"distanceM": 0.0025},
    "roughness": {"base": 0.9, "crest": 0.9, "cavityGain": 0.08, "fuzzGain": 0.0},
    "lum": {"backing": 0.05, "cavity": 0.65, "crest": 0.35},
    "render": {"filterWidthPx": 1.0},
}


def describe():
    """Recipe and palette documentation as data (``rk microsurface describe``)."""
    return {
        "kinds": sorted(KINDS),
        "recipe": DEFAULT_RECIPE,
        "recipeNotes": {
            "rows, stitches, rowPitchM": "patch size W = rows * rowPitchM (metres); square; stitch pitch = W / stitches",
            "pileHeightM": "[lo, hi] metres; each loop's top above the backing",
            "yarn.segmentsPerLoop": "colour segments per ply along a loop: mask R changes per segment (fine heather speckle); 0 = whole ply",
            "yarn.plies": "2 or 3 twisted plies swept to tubes; diameterM is the whole yarn",
            "loop.*": "irregularity: crown footprint length (x stitch pitch), lean, bow, rotation, row wander (smooth, wanderCycles per patch), stagger",
            "roughness": "base on legs/cavities, crest on loop tops (mask G, squared), plus cavityGain * (1 - AO)",
            "fuzz": "short hairs per loop (set perLoop 0 to switch off)",
            "$spec": 'any number may be {"$spec": "/json/pointer", "pick": "value|mid|lo|hi"} into recipe.specFile',
        },
        "palette": DEFAULT_PALETTE,
        "paletteNotes": {
            "a, b": "heather colours: hex string (sRGB) or [r, g, b] (linear)",
            "mix": "fraction of plies in colour b (0..1): plies with mask R < mix are b",
            "crestLift": "brightens crests, 0 = lum map as baked",
            "cavityDarkening": "darkens occluded pixels further, 0 = lum map as baked",
            "loopTone": "per-loop luminance variation (+-), from mask B",
            "backing": "colour of the primary backing seen in cavities (hex or linear triple), shaded by its own occlusion",
            "targetY": "optional linear luminance the whole map is scaled to (None = as computed)",
            "plyWeight": "1 = heather by ply segment (mask R); < 1 = blend with isotropic fibre noise (fibre heather), exact mix by rank",
            "fibreCellM": "correlation length of the fibre-scale noise in metres",
            "mesoAmplitude, mesoCellM": "tileable luminance drift (+-fraction) at a cell size in metres",
        },
    }


DEFAULT_PALETTE = {
    "name": "default",
    "a": "#B8A83C",
    "b": "#EDE6B8",
    "mix": 0.3,
    "crestLift": 0.2,
    "cavityDarkening": 0.2,
    "loopTone": 0.08,
    "backing": [0.04, 0.035, 0.02],
    "targetY": None,
    "plyWeight": 1.0,
    "fibreCellM": 0.0005,
    "mesoAmplitude": 0.0,
    "mesoCellM": 0.05,
    "noiseSeed": 7,
}


# ---- spec pointers ---------------------------------------------------------------------------------
def _pointer(doc, ptr):
    cur = doc
    for part in [p for p in ptr.split("/") if p]:
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    return cur


def _pick(value, how):
    """One number or colour out of a spec value. A value is a number, a ``[lo, hi]`` range, or a range
    of colours ``[[r, g, b], [r, g, b]]``. ``how``: value | mid | lo | hi | luma (luminance of the
    middle colour)."""
    if isinstance(value, dict) and "value" in value:
        value = value["value"]
    if isinstance(value, list) and value and isinstance(value[0], list):
        lo, hi = value[0], value[-1]
        mid = [0.5 * (a + b) for a, b in zip(lo, hi)]
        if how == "luma":
            return 0.2126 * mid[0] + 0.7152 * mid[1] + 0.0722 * mid[2]
        return {"value": value, "mid": mid, "lo": lo, "hi": hi}[how]
    if isinstance(value, list):
        return {"value": value, "mid": 0.5 * (value[0] + value[-1]), "lo": value[0], "hi": value[-1]}[how]
    return value


def resolve_refs(doc, base_dir=".", spec=None):
    """``(doc with every {"$spec": ptr, "pick": ..} replaced, list of what was read)``. The spec is
    ``spec`` or the file named by ``doc["specFile"]`` (relative to ``base_dir``)."""
    if spec is None and isinstance(doc, dict) and doc.get("specFile"):
        with open(os.path.join(base_dir, doc["specFile"])) as fh:
            spec = json.load(fh)
    used = []

    def walk(node):
        if isinstance(node, dict):
            if "$spec" in node:
                if spec is None:
                    raise ValueError("uses $spec but has no specFile")
                value = _pick(_pointer(spec, node["$spec"]), node.get("pick", "value"))
                if value is None:
                    raise ValueError("spec value %s is null" % node["$spec"])
                used.append({"pointer": node["$spec"], "pick": node.get("pick", "value"), "value": value})
                return value
            return {k: walk(v) for k, v in node.items() if k not in ("note", "notes")}
        if isinstance(node, list):
            return [walk(v) for v in node]
        return node

    return walk(doc), used


def resolve(recipe, base_dir=".", spec=None):
    """Return ``recipe`` with every ``{"$spec": ptr, "pick": ..}`` replaced by the spec value, and
    ``resolved`` listing what was read (for the manifest). Missing keys fall back to DEFAULT_RECIPE."""
    walked, used = resolve_refs(recipe, base_dir, spec)
    out = _merge(DEFAULT_RECIPE, walked)
    out["resolved"] = used
    return out


def _merge(base, over):
    out = {}
    for k in set(base) | set(over):
        if k in over and k in base and isinstance(base[k], dict) and isinstance(over[k], dict):
            out[k] = _merge(base[k], over[k])
        elif k in over:
            out[k] = over[k]
        else:
            out[k] = base[k]
    return out


# ---- geometry (numpy only) ---------------------------------------------------------------------------
class Geometry:
    """Quads with per-vertex attributes, in metres, plus the patch size. Tileable: it holds the copies
    of whatever crosses the patch border, out to ``pad_m``."""

    def __init__(self, verts, quads, attrs, size_m, info):
        self.verts = verts  # (V, 3) float32, metres
        self.quads = quads  # (F, 4) int32
        self.attrs = attrs  # name -> (V,) float32: ply, crest, loop, lum
        self.size_m = size_m
        self.info = info


def _frames(curve):
    """Rotation-minimising frames of curves (n, k, 3): tangent, normal, binormal."""
    t = np.gradient(curve, axis=1)
    t /= np.linalg.norm(t, axis=2, keepdims=True) + 1e-12
    n = np.zeros_like(t)
    ref = np.array([1.0, 0.0, 0.0])
    n0 = ref - (t[:, 0] @ ref)[:, None] * t[:, 0]
    bad = np.linalg.norm(n0, axis=1) < 1e-3
    n0[bad] = np.array([0.0, 1.0, 0.0]) - (t[bad, 0, 1])[:, None] * t[bad, 0]
    n[:, 0] = n0 / np.linalg.norm(n0, axis=1, keepdims=True)
    for i in range(1, curve.shape[1]):
        v = n[:, i - 1] - (np.einsum("ij,ij->i", n[:, i - 1], t[:, i]))[:, None] * t[:, i]
        n[:, i] = v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-12)
    b = np.cross(t, n)
    return t, n, b


def _tube_faces(rings, sides):
    """Quads of one open tube of ``rings`` rings with ``sides`` vertices, outward when the ring runs
    from the normal toward the binormal (see :func:`_frames`)."""
    i, j = np.meshgrid(np.arange(rings - 1), np.arange(sides), indexing="ij")
    j2 = (j + 1) % sides
    a = i * sides + j
    b = i * sides + j2
    c = (i + 1) * sides + j2
    d = (i + 1) * sides + j
    return np.stack([a, b, c, d], axis=-1).reshape(-1, 4)


def loop_pile(r, rng):
    """Loop pile on a torus: wavy jittered rows of loops, each a 2 to 3 ply twisted yarn arch."""
    rows, stitches = int(r["rows"]), int(r["stitches"])
    pr = float(r["rowPitchM"])
    size = rows * pr
    ps = size / stitches
    y, lp, tb = r["yarn"], r["loop"], r["tube"]
    plies = int(y["plies"])
    if plies not in (2, 3):
        raise ValueError("yarn.plies must be 2 or 3")
    ns, sides = int(tb["samples"]), int(tb["sides"])
    yarn_r = 0.5 * float(y["diameterM"])
    s_ = math.sin(math.pi / plies)
    ply_r = yarn_r * s_ / (1.0 + s_)
    helix = (yarn_r - ply_r) * float(y["plySeparation"])
    ply_r = yarn_r - helix  # nested plies fill the same yarn envelope (separation < 1 fuses them)
    n = rows * stitches

    ri, ki = np.meshgrid(np.arange(rows), np.arange(stitches), indexing="ij")
    ri, ki = ri.ravel(), ki.ravel()
    stagger = rng.random(rows) * float(lp["stitchStagger"])
    cx = (ki + 0.5 + stagger[ri]) * ps + rng.normal(0, float(lp["positionJitter"]), n) * ps
    # row centre lines wander as two periodic sinusoids per row (integer cycles over W: tiles)
    wc = [int(v) for v in lp["wanderCycles"]]
    f1 = rng.integers(wc[0], wc[1] + 1, rows)
    f2 = np.maximum(1, np.rint(f1 * rng.uniform(1.4, 2.0, rows))).astype(int)
    p1, p2 = rng.random(rows) * 2 * np.pi, rng.random(rows) * 2 * np.pi
    wander = float(lp["rowWander"]) * pr * (0.65 * np.sin(2 * np.pi * f1[ri] * cx / size + p1[ri]) + 0.35 * np.sin(2 * np.pi * f2[ri] * cx / size + p2[ri]))
    cy = (ri + 0.5) * pr + wander + rng.normal(0, float(lp["rowJitter"]), n) * pr
    cx = np.mod(cx, size)
    cy = np.mod(cy, size)

    lo, hi = (float(v) for v in r["pileHeightM"])
    H = rng.uniform(lo, hi, n) * np.clip(1.0 + rng.normal(0, float(r["heightJitter"]), n), 0.6, 1.4)
    L = np.maximum(ps * rng.uniform(*lp["lengthFactor"], n) - float(y["diameterM"]), float(lp["minCentreM"]))
    lean = rng.uniform(*lp["lean"], n) * H
    bow = rng.normal(0, float(lp["bow"]), n) * L
    theta = np.clip(rng.normal(0, np.radians(float(lp["rotationDeg"])), n), -2.5 * np.radians(float(lp["rotationDeg"])), 2.5 * np.radians(float(lp["rotationDeg"])))
    q = rng.uniform(*lp["shape"], n)
    embed = float(lp["embedM"])
    phase0 = rng.random(n) * 2 * np.pi
    ply_u = rng.random((n, plies))
    nseg = int(y["segmentsPerLoop"])
    seg_u = rng.random((n, plies, max(nseg, 1)))
    loop_id = rng.random(n)

    t = np.linspace(0.0, 1.0, ns)
    phi = np.pi * t
    sphi = np.sin(phi)[None, :]
    a = -0.5 * L[:, None] * np.cos(phi)[None, :]
    s = lean[:, None] * sphi + bow[:, None] * sphi
    top = (H - yarn_r)[:, None]
    z = -embed + (top + embed) * sphi ** q[:, None]
    c, sn = np.cos(theta)[:, None], np.sin(theta)[:, None]
    cl = np.stack([cx[:, None] + a * c - s * sn, cy[:, None] + a * sn + s * c, z], axis=2)  # (n, ns, 3)

    tt, nn, bb = _frames(cl)
    arc = np.concatenate([np.zeros((n, 1)), np.cumsum(np.linalg.norm(np.diff(cl, axis=1), axis=2), axis=1)], axis=1)
    alpha = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ca, sa = np.cos(alpha)[None, None, :, None], np.sin(alpha)[None, None, :, None]
    blocks, crest_b, ply_b = [], [], []
    ply_centres = []
    for p in range(plies):
        ang = phase0[:, None] + 2 * np.pi * p / plies + 2 * np.pi * float(y["twistTurnsPerM"]) * arc
        pc = cl + helix * (np.cos(ang)[..., None] * nn + np.sin(ang)[..., None] * bb)
        ply_centres.append(pc)
        _, pn, pb = _frames(pc)
        ring = pc[:, :, None, :] + ply_r * (ca * pn[:, :, None, :] + sa * pb[:, :, None, :])  # (n, ns, sides, 3)
        blocks.append(ring)
        crest = np.clip((pc[:, :, 2] + embed) / np.maximum(top + embed, 1e-9), 0.0, 1.0)
        crest_b.append(np.repeat(crest[:, :, None], sides, axis=2))
        if nseg > 0:  # fine heather: a random colour number per ply segment
            idx = np.minimum((np.arange(ns) * nseg) // ns, nseg - 1)
            ply_b.append(np.broadcast_to(seg_u[:, p, :][:, idx][:, :, None], (n, ns, sides)))
        else:
            ply_b.append(np.broadcast_to(ply_u[:, p][:, None, None], (n, ns, sides)))
    per = ns * sides
    yarn_v = np.stack(blocks, axis=1).reshape(n, plies * per, 3)
    yarn_crest = np.stack(crest_b, axis=1).reshape(n, plies * per)
    yarn_ply = np.stack(ply_b, axis=1).reshape(n, plies * per)
    yarn_loop = np.broadcast_to(loop_id[:, None], (n, plies * per))
    tube_q = _tube_faces(ns, sides)

    # ---- fibre fuzz: short hairs off the plies --------------------------------------------------------
    fz = r["fuzz"]
    counts = rng.poisson(float(fz["perLoop"]), n) if float(fz["perLoop"]) > 0 else np.zeros(n, int)
    owner = np.repeat(np.arange(n), counts)
    m = owner.size
    fuzz_v = fuzz_ply = fuzz_loop = None
    if m:
        ti = rng.integers(int(0.1 * ns), int(0.9 * ns), m)
        pp = rng.integers(0, plies, m)
        pcs = np.stack(ply_centres, axis=1)  # (n, plies, ns, 3)
        base = pcs[owner, pp, ti]
        out_dir = base - cl[owner, ti]
        out_dir /= np.linalg.norm(out_dir, axis=1, keepdims=True) + 1e-12
        d = out_dir * 0.8 + rng.normal(0, 0.6, (m, 3)) + np.array([0, 0, 0.4])
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        ln = rng.uniform(*fz["lengthM"], m)
        bend = rng.normal(0, 0.5, (m, 3))
        p0 = base + out_dir * ply_r * 0.5
        p1 = p0 + d * ln[:, None] * 0.5 + bend * ln[:, None] * 0.1
        p2 = p1 + d * ln[:, None] * 0.5 + bend * ln[:, None] * 0.25
        fc = np.stack([p0, p1, p2], axis=1)
        _, fn, fb = _frames(fc)
        fa = np.linspace(0, 2 * np.pi, 3, endpoint=False)
        ring = fc[:, :, None, :] + float(fz["radiusM"]) * (np.cos(fa)[None, None, :, None] * fn[:, :, None, :] + np.sin(fa)[None, None, :, None] * fb[:, :, None, :])
        fuzz_v = ring.reshape(m, 9, 3)
        fu = rng.random(m) if fz["randomColour"] else ply_u[owner, pp]  # hairs take colour B at the palette mix
        fuzz_ply = np.broadcast_to(fu[:, None], (m, 9))
        fuzz_loop = np.broadcast_to(loop_id[owner][:, None], (m, 9))
    fuzz_q = _tube_faces(3, 3)

    # ---- torus: copies of everything that reaches into the visible window (+ pad) -----------------------
    pad = float(r["ao"]["distanceM"]) * 1.2 + 2 * ps
    lo_xy, hi_xy = yarn_v[:, :, :2].min(axis=1), yarn_v[:, :, :2].max(axis=1)
    verts, quads, A_ply, A_crest, A_loop, A_lum = [], [], [], [], [], []
    base_i = 0
    n_copies = 0
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            sh = np.array([dx * size, dy * size])
            sel = np.nonzero(
                (hi_xy[:, 0] + sh[0] >= -pad) & (lo_xy[:, 0] + sh[0] <= size + pad)
                & (hi_xy[:, 1] + sh[1] >= -pad) & (lo_xy[:, 1] + sh[1] <= size + pad)
            )[0]
            if sel.size == 0:
                continue
            n_copies += sel.size
            v = yarn_v[sel].copy()
            v[:, :, 0] += sh[0]
            v[:, :, 1] += sh[1]
            verts.append(v.reshape(-1, 3))
            A_ply.append(yarn_ply[sel].reshape(-1))
            A_crest.append(yarn_crest[sel].reshape(-1))
            A_loop.append(yarn_loop[sel].reshape(-1))
            A_lum.append(np.ones(sel.size * plies * per, np.float32))
            tube_base = base_i + np.arange(sel.size * plies) * per
            quads.append((tube_base[:, None, None] + tube_q[None]).reshape(-1, 4))
            base_i += sel.size * plies * per
            if m:
                fsel = np.nonzero(np.isin(owner, sel))[0]
                if fsel.size:
                    fv = fuzz_v[fsel].copy()
                    # owner indices of the selected loops are shifted by the same copy
                    fv[:, :, 0] += sh[0]
                    fv[:, :, 1] += sh[1]
                    verts.append(fv.reshape(-1, 3))
                    A_ply.append(fuzz_ply[fsel].reshape(-1))
                    A_crest.append(np.ones(fsel.size * 9, np.float32))
                    A_loop.append(fuzz_loop[fsel].reshape(-1))
                    A_lum.append(np.ones(fsel.size * 9, np.float32))
                    fb_ = base_i + np.arange(fsel.size) * 9
                    quads.append((fb_[:, None, None] + fuzz_q[None]).reshape(-1, 4))
                    base_i += fsel.size * 9
    # backing: one quad under everything, dark
    e = -pad - 2 * ps
    bq = np.array([[e, e, 0.0], [size - e, e, 0.0], [size - e, size - e, 0.0], [e, size - e, 0.0]])
    verts.append(bq)
    quads.append(np.array([[base_i, base_i + 1, base_i + 2, base_i + 3]]))
    A_ply.append(np.zeros(4))
    A_crest.append(np.zeros(4))
    A_loop.append(np.zeros(4))
    A_lum.append(np.full(4, float(r["lum"]["backing"])))
    attrs = {
        "ply": np.concatenate(A_ply).astype(np.float32),
        "crest": np.concatenate(A_crest).astype(np.float32),
        "loop": np.concatenate(A_loop).astype(np.float32),
        "lum": np.concatenate(A_lum).astype(np.float32),
    }
    V = np.concatenate(verts).astype(np.float32)
    F = np.concatenate(quads).astype(np.int32)
    info = {
        "patchSizeM": size,
        "rowPitchM": pr,
        "stitchPitchM": ps,
        "loops": int(n),
        "loopCopiesInWindow": int(n_copies),
        "fuzzHairs": int(m),
        "plies": plies,
        "plyRadiusM": ply_r,
        "yarnRadiusM": yarn_r,
        "vertices": int(V.shape[0]),
        "triangles": int(F.shape[0] * 2),
        "heightMaxM": float(V[:, 2].max()),
        "padM": pad,
    }
    return Geometry(V, F, attrs, size, info)


KINDS = {"loop_pile": loop_pile}


def make_geometry(recipe, base_dir=".", spec=None):
    """``(Geometry, resolved recipe)`` for a recipe dict (see :func:`describe`)."""
    r = resolve(recipe, base_dir, spec)
    if r["kind"] not in KINDS:
        raise ValueError("unknown kind %r; known: %s" % (r["kind"], ", ".join(sorted(KINDS))))
    rng = np.random.default_rng(int(r["seed"]))
    return KINDS[r["kind"]](r, rng), r


# ---- map maths (numpy only) ----------------------------------------------------------------------------
def gaussian_blur_periodic(a, sigma_px):
    """Gaussian blur with wrap-around (FFT), so a tiling map keeps tiling."""
    h, w = a.shape[:2]
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    k = np.exp(-2.0 * (np.pi * sigma_px) ** 2 * (fx**2 + fy**2))
    return np.real(np.fft.ifft2(np.fft.fft2(a) * k))


def cavity_from_height(height, texel_m, height_range_m, radius_m=0.0006, gain=4.0):
    """0.5 flat, brighter on convex crests, darker in concave cavities: (height - blurred height) as a
    fraction of the physical height range, scaled by ``gain``."""
    sigma = max(radius_m / texel_m, 1.0)
    d = (height - gaussian_blur_periodic(height, sigma)) * height_range_m
    return np.clip(0.5 + gain * d / max(radius_m, 1e-9) * 0.5, 0.0, 1.0)


def roughness_map(ao, cavity, p, crest=None):
    """Roughness = base (legs, cavities) blending to ``crest`` on loop tops (crest mask squared) +
    cavityGain * (1 - ao) + fuzzGain where the cavity map is convex fuzz."""
    base = float(p["base"])
    if crest is not None:
        base = base + (float(p["crest"]) - base) * np.clip(crest, 0.0, 1.0) ** 2
    return np.clip(base + float(p["cavityGain"]) * (1.0 - ao) + float(p["fuzzGain"]) * (cavity - 0.5), 0.0, 1.0)


def lum_map(ao, crest, tone, p):
    """Neutral structure shading: yarn/backing tone x occlusion x crest."""
    shade = (1.0 - float(p["cavity"])) + float(p["cavity"]) * ao
    return np.clip(tone * shade * (1.0 - 0.5 * float(p["crest"]) + float(p["crest"]) * crest), 0.0, 1.0)


def srgb_to_linear(a):
    a = np.asarray(a, dtype=np.float64)
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(a):
    a = np.clip(np.asarray(a, dtype=np.float64), 0.0, 1.0)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)


def parse_colour(c):
    """Linear RGB triple from a hex string (sRGB) or a list (already linear)."""
    if isinstance(c, str):
        h = c.lstrip("#")
        if len(h) != 6:
            raise ValueError("colour must be #RRGGBB, got %r" % c)
        return srgb_to_linear(np.array([int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]))
    arr = np.asarray(c, dtype=np.float64)
    if arr.shape != (3,):
        raise ValueError("colour must be hex or [r, g, b] linear, got %r" % (c,))
    return arr


def luma(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def periodic_noise(shape, sigma_px, seed):
    """Tileable noise, uniform on 0..1 (rank transform), correlation length ~ ``sigma_px`` pixels."""
    rng = np.random.default_rng(int(seed))
    n = gaussian_blur_periodic(rng.standard_normal(shape), max(float(sigma_px), 0.01)) if sigma_px > 0.3 else rng.standard_normal(shape)
    ranks = np.empty(n.size)
    ranks[np.argsort(n, axis=None)] = np.arange(n.size)
    return (ranks / max(n.size - 1, 1)).reshape(shape)


def colour_map(mask, ao, lum, palette, backing_tone=0.05, texel_m=None):
    """Linear colour (h, w, 3) from the structure maps and a palette dict. Pure image maths.

    Heather: ``plyWeight`` 1 colours by the mask R (ply segments); below 1 the colour-B score blends the
    ply number with isotropic fibre-scale noise (cell ``fibreCellM``), then plies take colour B at exactly
    ``mix`` by rank (fibre heather: salt-and-pepper, no direction). ``mesoAmplitude`` adds a
    tileable +-luminance tone drift with cell ``mesoCellM``."""
    pal = dict(DEFAULT_PALETTE, **palette)
    A, B, back = parse_colour(pal["a"]), parse_colour(pal["b"]), parse_colour(pal["backing"])
    soft = 0.03
    score = mask[..., 0]
    pw = float(pal["plyWeight"])
    if pw < 1.0:
        texel = texel_m or 0.0003
        fibre = periodic_noise(score.shape, 0.5 * float(pal["fibreCellM"]) / texel, pal["noiseSeed"])
        sc = pw * score + (1.0 - pw) * fibre
        order = np.empty(sc.size)
        order[np.argsort(sc, axis=None)] = np.arange(sc.size)
        score = (order / max(sc.size - 1, 1)).reshape(sc.shape)
    wb = np.clip((float(pal["mix"]) - score) / soft + 0.5, 0.0, 1.0)[..., None]
    yarn = A * (1 - wb) + B * wb
    tone = 1.0 + float(pal["loopTone"]) * (mask[..., 2] - 0.5) * 2.0
    adj = (1.0 + float(pal["crestLift"]) * (mask[..., 1] - 0.5) * 2.0) * (1.0 - float(pal["cavityDarkening"]) * (1.0 - ao))
    # yarn colour carries the structure shading; the backing shows where the yarn is absent
    is_yarn = np.clip((lum - backing_tone) / 0.15, 0.0, 1.0)[..., None]
    back_shade = np.clip(lum / max(backing_tone, 1e-6), 0.0, 1.0)  # the backing's own occlusion, 0..1
    col = yarn * (tone * adj * lum)[..., None] * is_yarn + back * back_shade[..., None] * (1 - is_yarn)
    if float(pal["mesoAmplitude"]) > 0 and texel_m:
        meso = periodic_noise(score.shape, 0.5 * float(pal["mesoCellM"]) / texel_m, int(pal["noiseSeed"]) + 1)
        col = col * (1.0 + float(pal["mesoAmplitude"]) * (meso - 0.5) * 2.0)[..., None]
    col = np.maximum(col, 0.0)
    if pal.get("targetY"):
        col *= float(pal["targetY"]) / max(float(luma(col).mean()), 1e-9)
    return col


# ---- files ---------------------------------------------------------------------------------------------
def _stem(manifest):
    return manifest["stem"]


def _path(out_dir, stem, name):
    return os.path.join(out_dir, "%s_%s.png" % (stem, name))


def load_manifest(out_dir):
    with open(os.path.join(out_dir, "manifest.json")) as fh:
        return json.load(fh)


def _load_map(out_dir, manifest, name):
    arr, _ = pngio.read_png(_path(out_dir, _stem(manifest), name))
    return arr


def flip_green(normal):
    """DirectX normal map from the OpenGL one (invert green)."""
    out = np.array(normal, copy=True)
    out[..., 1] = 1.0 - out[..., 1]
    return out


def colorize(out_dir, palette, overrides=None, stem=None):
    """Colour the structure maps in ``out_dir`` with ``palette`` (a dict, or a path to a JSON file) and
    write ``<stem>_color.png`` plus ``colour.json``. Structure maps are only read, never written.
    Returns the colour record (palette, mean linear colour, hash). numpy only, seconds."""
    base = "."
    if isinstance(palette, str):
        base = os.path.dirname(os.path.abspath(palette))
        with open(palette) as fh:
            palette = json.load(fh)
    palette, used = resolve_refs(palette, base)
    pal = dict(DEFAULT_PALETTE, **{k: v for k, v in palette.items() if k != "specFile"})
    pal.update(overrides or {})
    man = load_manifest(out_dir)
    if stem:
        man = dict(man, stem=stem)
    mask = _load_map(out_dir, man, "mask")
    ao = _load_map(out_dir, man, "ao")[..., 0]
    lum = _load_map(out_dir, man, "lum")[..., 0]
    lin = colour_map(mask, ao, lum, pal, float(man.get("recipe", {}).get("lum", {}).get("backing", 0.05)), man.get("texelM"))
    path = _path(out_dir, _stem(man), "color")
    digest = pngio.write_png(path, linear_to_srgb(lin), bits=8)
    rec = {
        "palette": {k: pal[k] for k in sorted(pal)},
        "resolved": used,
        "file": os.path.basename(path),
        "sha256": digest,
        "meanLinear": [round(float(v), 5) for v in lin.mean(axis=(0, 1))],
        "meanLuminance": round(float(luma(lin).mean()), 5),
        "structureHashesUntouched": {k: v for k, v in man["maps"].items() if k != "color"},
    }
    with open(os.path.join(out_dir, "colour.json"), "w") as fh:
        json.dump(rec, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return rec


# ---- Blender: render the geometry into maps ---------------------------------------------------------------
def _mesh_from_geometry(geo, name="microsurface"):
    import bpy

    from . import units

    k = units.m(1.0)  # units per metre
    me = bpy.data.meshes.new(name)
    nv, nf = geo.verts.shape[0], geo.quads.shape[0]
    me.vertices.add(nv)
    me.vertices.foreach_set("co", (geo.verts.astype(np.float64) * k).astype(np.float32).ravel())
    me.loops.add(nf * 4)
    me.loops.foreach_set("vertex_index", geo.quads.astype(np.int32).ravel())
    me.polygons.add(nf)
    me.polygons.foreach_set("loop_start", (np.arange(nf, dtype=np.int32) * 4))
    me.update(calc_edges=True)
    me.shade_smooth()
    for key, vals in geo.attrs.items():
        at = me.attributes.new("ms_" + key, "FLOAT", "POINT")
        at.data.foreach_set("value", vals)
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _emission_material(name, build):
    """Material with only an Emission shader whose colour is ``build(nodes, links)`` -> output socket."""
    import bpy

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    sock = build(nt.nodes, nt.links)
    nt.links.new(sock, em.inputs["Color"])
    return mat


def _attr(nodes, name):
    n = nodes.new("ShaderNodeAttribute")
    n.attribute_type = "GEOMETRY"
    n.attribute_name = name
    return n.outputs["Fac"]


def _pass_materials(geo, mpu, ao_distance_m, ao_samples):
    from . import units

    zmax = geo.info["heightMaxM"]
    mats = {}

    def height(nodes, links):
        pos = nodes.new("ShaderNodeNewGeometry")
        sep = nodes.new("ShaderNodeSeparateXYZ")
        links.new(pos.outputs["Position"], sep.inputs["Vector"])
        mul = nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = mpu / zmax
        links.new(sep.outputs["Z"], mul.inputs[0])
        comb = nodes.new("ShaderNodeCombineXYZ")
        for i in ("X", "Y", "Z"):
            links.new(mul.outputs["Value"], comb.inputs[i])
        return comb.outputs["Vector"]

    def normal(nodes, links):
        g = nodes.new("ShaderNodeNewGeometry")
        vm = nodes.new("ShaderNodeVectorMath")
        vm.operation = "MULTIPLY_ADD"
        vm.inputs[1].default_value = (0.5, 0.5, 0.5)
        vm.inputs[2].default_value = (0.5, 0.5, 0.5)
        links.new(g.outputs["Normal"], vm.inputs[0])
        return vm.outputs["Vector"]

    def ao(nodes, links):
        n = nodes.new("ShaderNodeAmbientOcclusion")
        n.samples = ao_samples
        n.inside = False
        n.only_local = False
        n.inputs["Distance"].default_value = units.m(ao_distance_m)
        comb = nodes.new("ShaderNodeCombineXYZ")
        for i in ("X", "Y", "Z"):
            links.new(n.outputs["AO"], comb.inputs[i])
        return comb.outputs["Vector"]

    def mask(nodes, links):
        comb = nodes.new("ShaderNodeCombineXYZ")
        for i, a in zip(("X", "Y", "Z"), ("ms_ply", "ms_crest", "ms_loop")):
            links.new(_attr(nodes, a), comb.inputs[i])
        return comb.outputs["Vector"]

    def lum(nodes, links):
        comb = nodes.new("ShaderNodeCombineXYZ")
        a = _attr(nodes, "ms_lum")
        for i in ("X", "Y", "Z"):
            links.new(a, comb.inputs[i])
        return comb.outputs["Vector"]

    for name, fn in (("height", height), ("normal", normal), ("ao", ao), ("mask", mask), ("lum", lum)):
        mats[name] = _emission_material("ms_pass_" + name, fn)
    return mats


def _render_exr(scene, path):
    import bpy

    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path, check_existing=False)
    try:
        img.colorspace_settings.name = "Non-Color"
    except TypeError:
        pass
    w, h = img.size
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    os.remove(path)
    return arr.reshape(h, w, 4)[:, :, :3].astype(np.float64)


def bake_geometry(geo, recipe, out_dir, res=1024, samples=48, stem="ms"):
    """Render ``geo`` into the structure maps in ``out_dir``. Headless. Returns the manifest dict."""
    import bpy

    from . import contract, geometry, kit_info, render, units

    contract.require_background("microsurface.bake_geometry")
    os.makedirs(out_dir, exist_ok=True)
    geometry.new_scene()
    scene = bpy.context.scene
    for o in list(scene.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    obj = _mesh_from_geometry(geo)
    mpu = units.metres_per_unit()
    size_u = units.m(geo.size_m)
    cam_d = bpy.data.cameras.new("ms_cam")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = size_u
    cam_d.clip_start = 0.001
    cam_d.clip_end = units.m(1.0)
    cam = bpy.data.objects.new("ms_cam", cam_d)
    scene.collection.objects.link(cam)
    cam.location = (size_u / 2, size_u / 2, units.m(geo.info["heightMaxM"] + 0.05))
    cam.rotation_euler = (0.0, 0.0, 0.0)  # looks down -Z, +Y up in the picture
    scene.camera = cam
    world = bpy.data.worlds.new("ms_world")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Strength"].default_value = 0.0
    scene.world = world
    st = render.setup_cycles(samples=samples, resolution=(res, res), denoise=False, device="cpu", seed=int(recipe["seed"]))
    scene.cycles.filter_width = float(recipe["render"]["filterWidthPx"])
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.max_bounces = 0
    scene.render.use_persistent_data = True
    scene.render.dither_intensity = 0.0
    scene.display_settings.display_device = "sRGB"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    scene.render.image_settings.file_format = "OPEN_EXR"
    scene.render.image_settings.color_depth = "32"
    scene.render.image_settings.color_mode = "RGB"
    mats = _pass_materials(geo, mpu, recipe["ao"]["distanceM"], 16)
    out = {}
    for name in ("height", "normal", "ao", "mask", "lum"):
        obj.data.materials.clear()
        obj.data.materials.append(mats[name])
        scene.cycles.samples = samples * (2 if name == "ao" else 1)
        out[name] = _render_exr(scene, os.path.join(out_dir, "_tmp_%s.exr" % name))

    height = np.clip(out["height"][..., 0], 0.0, 1.0)
    n = out["normal"] * 2.0 - 1.0
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9
    normal = n * 0.5 + 0.5
    aom = np.clip(out["ao"][..., 0], 0.0, 1.0)
    mask = np.clip(out["mask"], 0.0, 1.0)
    # lum from the lum attribute is the tone (1 yarn, small backing); the shading is applied here
    tone = out["lum"][..., 0]
    texel = geo.size_m / res
    zmax = geo.info["heightMaxM"]
    cav = cavity_from_height(height, texel, zmax)
    rough = roughness_map(aom, cav, recipe["roughness"], mask[..., 1])
    lum = lum_map(aom, mask[..., 1], tone, recipe["lum"])
    maps = {
        "height": (height, 16),
        "normal": (normal, 8),
        "ao": (aom, 8),
        "cavity": (cav, 8),
        "rough": (rough, 8),
        "metal": (np.zeros_like(rough), 8),
        "mask": (mask, 8),
        "lum": (lum, 8),
    }
    hashes = {}
    for name, (arr, bits) in maps.items():
        hashes[name] = pngio.write_png(_path(out_dir, stem, name), arr, bits)
    info = kit_info()
    manifest = {
        "schemaVersion": SCHEMA_VERSION,
        "stem": stem,
        "kind": recipe["kind"],
        "seed": int(recipe["seed"]),
        "recipe": {k: v for k, v in recipe.items()},
        "patchSizeM": geo.size_m,
        "patchSizeUnits": size_u,
        "resolution": res,
        "texelM": texel,
        "pixelsPerRowPitch": recipe["rowPitchM"] / texel,
        "pixelsPerStitch": geo.info["stitchPitchM"] / texel,
        "heightRangeM": zmax,
        "normalConvention": "tangent space, OpenGL (+Y up); DirectX: flip_green()",
        "geometry": geo.info,
        "render": dict(st, samples=samples, filterWidthPx=recipe["render"]["filterWidthPx"]),
        "kit": {"version": info["version"], "commit": info["commit"], "dirty": info["dirty"]},
        "blender": ".".join(str(v) for v in bpy.app.version),
        "numpy": np.__version__,
        "maps": hashes,
        "bits": {k: v[1] for k, v in maps.items()},
    }
    with open(os.path.join(out_dir, "manifest.json"), "w") as fh:
        json.dump(manifest, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return manifest


def build(recipe_path, out_dir, res=1024, samples=48, stem=None, seed=None, overrides=None):
    """Recipe file (or dict) -> geometry -> structure maps in ``out_dir``. Returns the manifest."""
    if isinstance(recipe_path, dict):
        recipe, base = recipe_path, "."
    else:
        with open(recipe_path) as fh:
            recipe = json.load(fh)
        base = os.path.dirname(os.path.abspath(recipe_path))
    if seed is not None:
        recipe = dict(recipe, seed=seed)
    if overrides:
        recipe = _merge(recipe, overrides)
    geo, resolved = make_geometry(recipe, base)
    return bake_geometry(geo, resolved, os.path.abspath(out_dir), res=res, samples=samples, stem=stem or recipe.get("stem") or "ms")


# ---- a Blender material from the maps (for previews) ---------------------------------------------------------
def material_from_maps(out_dir, name="microsurface", tile_size_m=None, stem=None, sheen=0.0, sheen_roughness=0.4):
    """Principled material from a map folder: colour (sRGB), roughness, OpenGL normal map. Carries
    ``tile_size_m`` / ``tile_size_units`` so the kit's world UVs tile it 1:1. Headless or GUI."""
    import bpy

    from . import units

    man = load_manifest(out_dir)
    stem = stem or man["stem"]
    tile = float(tile_size_m or man["patchSizeM"])
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

    def image(kind, srgb):
        img = bpy.data.images.load(_path(out_dir, stem, kind), check_existing=False)
        img.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = img
        node.interpolation = "Linear"
        node.extension = "REPEAT"
        return node

    col = image("color", True)
    rough = image("rough", False)
    nrm = image("normal", False)
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.space = "TANGENT"
    nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(rough.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(nrm.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    for key in ("Sheen Weight", "Sheen"):
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = sheen
            break
    if "Sheen Tint" in bsdf.inputs:  # tint the sheen with the yarn's own mean colour, so it does not desaturate
        carr, _ = pngio.read_png(_path(out_dir, stem, "color"))
        mean = srgb_to_linear(carr).mean(axis=(0, 1))
        try:
            bsdf.inputs["Sheen Tint"].default_value = (float(mean[0]), float(mean[1]), float(mean[2]), 1.0)
        except TypeError:
            pass
    if "Sheen Roughness" in bsdf.inputs:
        bsdf.inputs["Sheen Roughness"].default_value = sheen_roughness
    mat["sheen_weight"] = float(sheen)
    mat["tile_size_m"] = tile
    mat["tile_size_units"] = units.m(tile)
    mat["builder"] = "microsurface"
    return mat
