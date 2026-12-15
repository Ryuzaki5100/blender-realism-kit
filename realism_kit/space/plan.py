"""space.plan: the architectural plan (JSON, metres) and its validation. Pure Python, no Blender.

A plan describes one multi-storey space. Plan coordinates are metres, x east, y north, z up. Storey
``elevation`` is the finished floor level (top of the slab); the slab occupies
``[elevation - slabThickness, elevation]``; a suspended ceiling hangs at ``elevation + ceilingHeight``.

Top-level keys::

    schemaVersion  1
    name           element id
    storeys[]      {id, elevation, slabThickness, ceilingHeight, slab: {polygon, edge?, edges?}}
    finishes{}     id -> finish  (kind: maps | registry | plain | glass | emissive; see finishes.py)
    roles{}        surface role -> finish id (floor wall ceiling soffit fascia column skirting
                   parapet handrail glass trim connector)
    rooms[]        {id, storey, polygon, ceiling: {type grid|plain|none, height?, module?, finish?,
                   holes?: "auto"|[well ids], troffers?: {...}}}
    walls[]        {id, storey, a, b, thickness, spanStoreys | height, finish?, openings?, skirting?}
    wells[]        {id, storeys[], polygon, edge: {...}, edges?: {"<i>": {...}}}   slab openings
    columns[]      {id, at, shape rect|round, size | diameter, from, to, finish?}
    connectors[]   escalators, stairs (straight | spiral | helical), boxes, imported models
    fixtures[]     extra lights {id, storey, at, kind, kelvin, lumens, size}

Edge treatment (slab outline and wells): ``fasciaDepth`` (downstand below the slab soffit),
``fasciaThickness``, and ``parapet {type: none|solid|glass|railing, height, ...}``; per-edge
overrides by edge index (edge i runs from polygon[i] to polygon[i+1]).

Connector rules (owner, 2026-12-15, escalators only): parallel escalators serve different floor
ranges; two running the same direction differ at both ends; outer rail to outer rail is at least
``MIN_RAIL_GAP_M`` (12.5 studs = 2.8 m) so nobody can hop across; the span has no upper limit.
Stairs have no such rule (they go both ways); they vary by form instead.
"""

import json
import math
import os

SCHEMA_VERSION = 1
ROLES = ("floor", "wall", "ceiling", "soffit", "fascia", "column", "skirting", "parapet", "handrail",
         "glass", "trim", "connector")
PARAPET_TYPES = ("none", "solid", "glass", "railing")
CEILING_TYPES = ("grid", "plain", "none")
CONNECTOR_KINDS = ("escalator", "stair", "box", "model")
STAIR_FORMS = ("straight", "spiral", "helical")
FINISH_KINDS = ("maps", "registry", "plain", "glass", "emissive")
MIN_RAIL_GAP_M = 2.8  # 12.5 studs at 0.225 m
ESCALATOR_DEFAULTS = {"inclineDeg": 30.0, "stepWidth": 1.0125, "balustrade": 0.29, "landing": 1.503,
                      "truss": 1.0}


class PlanError(ValueError):
    pass


def load(path):
    with open(path) as fh:
        return json.load(fh)


# ---- derived geometry ------------------------------------------------------------------------------
def storey(plan, sid):
    for s in plan["storeys"]:
        if s["id"] == sid:
            return s
    raise PlanError("unknown storey %r" % (sid,))


def storey_index(plan, sid):
    for i, s in enumerate(plan["storeys"]):
        if s["id"] == sid:
            return i
    raise PlanError("unknown storey %r" % (sid,))


def soffit_z(plan, sid):
    """Underside of the slab of storey ``sid``."""
    s = storey(plan, sid)
    return s["elevation"] - s["slabThickness"]


def storey_above(plan, sid, n=1):
    i = storey_index(plan, sid) + n
    return plan["storeys"][i] if i < len(plan["storeys"]) else None


def ceiling_z(plan, room):
    s = storey(plan, room["storey"])
    c = room.get("ceiling") or {}
    return s["elevation"] + c.get("height", s["ceilingHeight"])


def wall_top_z(plan, wall):
    s = storey(plan, wall["storey"])
    if "height" in wall:
        return s["elevation"] + wall["height"]
    above = storey_above(plan, wall["storey"], int(wall.get("spanStoreys", 1)))
    if above is None:
        return s["elevation"] + s["ceilingHeight"]
    return above["elevation"] - above["slabThickness"]


def polygon_area(poly):
    a = 0.0
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        a += p[0] * q[1] - q[0] * p[1]
    return a / 2.0


def point_in_polygon(pt, poly):
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def bbox2(poly):
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return min(xs), min(ys), max(xs), max(ys)


def escalator_geometry(plan, c):
    """Numbers of an escalator/stair-like connector in metres: horizontal run, rise, total plan
    length, unit vectors. ``origin`` is the start of the low landing; ``heading`` (degrees,
    counter-clockwise from +x) points from the low end to the high end."""
    lo = storey(plan, c["from"])
    hi = storey(plan, c["to"])
    rise = hi["elevation"] - lo["elevation"]
    d = dict(ESCALATOR_DEFAULTS)
    d.update({k: c[k] for k in ESCALATOR_DEFAULTS if k in c})
    run = rise / math.tan(math.radians(d["inclineDeg"]))
    landing = d["landing"]
    length = landing * 2 + run
    h = math.radians(c.get("heading", 0.0))
    t = (math.cos(h), math.sin(h))
    n = (-t[1], t[0])
    width = d["stepWidth"] + 2 * d["balustrade"]
    return {"rise": rise, "run": run, "landing": landing, "length": length, "t": t, "n": n,
            "width": width, "incline": d["inclineDeg"], "truss": d["truss"], "stepWidth": d["stepWidth"],
            "balustrade": d["balustrade"], "storeysSpanned": storey_index(plan, c["to"]) - storey_index(plan, c["from"])}


def connector_point(plan, c, s):
    """(x, y, z_of_step_surface) at distance ``s`` m along the plan axis from the origin."""
    g = escalator_geometry(plan, c)
    lo = storey(plan, c["from"])["elevation"]
    o = c["origin"]
    x, y = o[0] + g["t"][0] * s, o[1] + g["t"][1] * s
    if s <= g["landing"]:
        z = lo
    elif s >= g["landing"] + g["run"]:
        z = lo + g["rise"]
    else:
        z = lo + (s - g["landing"]) * math.tan(math.radians(g["incline"]))
    return x, y, z


def connector_footprint(plan, c):
    """Plan polygon of the connector's outer width over its whole length (4 corners)."""
    g = escalator_geometry(plan, c)
    o = c["origin"]
    w = g["width"] / 2.0
    pts = []
    for s, side in ((0, -1), (g["length"], -1), (g["length"], 1), (0, 1)):
        pts.append([o[0] + g["t"][0] * s + g["n"][0] * w * side, o[1] + g["t"][1] * s + g["n"][1] * w * side])
    return pts


def connector_cut(plan, c, slab_sid, margin=0.15, headroom=2.1):
    """Plan polygon the slab of storey ``slab_sid`` must open to let connector ``c`` through, or None
    when it does not cross that slab. The opening starts where the step line is ``headroom`` below
    the slab soffit, and ends where the truss bottom clears the slab top (or at the high comb when
    the connector lands on this slab)."""
    g = escalator_geometry(plan, c)
    lo_i, hi_i = storey_index(plan, c["from"]), storey_index(plan, c["to"])
    k = storey_index(plan, slab_sid)
    if not (lo_i < k <= hi_i):
        return None
    s = storey(plan, slab_sid)
    z0 = storey(plan, c["from"])["elevation"]
    tan = math.tan(math.radians(g["incline"]))
    below = plan["storeys"][k - 1]
    # head clearance is to whichever is lower, the suspended ceiling of the storey below or the soffit
    z_soffit = min(s["elevation"] - s["slabThickness"], below["elevation"] + below["ceilingHeight"])
    s_start = g["landing"] + (z_soffit - headroom - z0) / tan
    s_end = g["length"] - g["landing"] * 0.4 if k == hi_i else g["landing"] + (s["elevation"] + g["truss"] - z0) / tan
    s_start = max(0.0, s_start - margin)
    s_end = min(g["length"], s_end + margin)
    w = g["width"] / 2.0 + margin
    o = c["origin"]
    pts = []
    for ss, side in ((s_start, -1), (s_end, -1), (s_end, 1), (s_start, 1)):
        pts.append([o[0] + g["t"][0] * ss + g["n"][0] * w * side, o[1] + g["t"][1] * ss + g["n"][1] * w * side])
    return pts


GUARD_HEIGHT_M = 1.1
CUT_EDGE_DEFAULT = {"fasciaDepth": 0.36, "fasciaThickness": 0.2, "parapet": {"type": "glass", "height": GUARD_HEIGHT_M}}


def cut_edge_config(plan, c):
    """Edge treatment of a connector's floor cut: every free edge gets a glass guard (1.1 m), a fascia
    and a soffit, unless the plan says otherwise (which ``validate`` then flags)."""
    cfg = dict(CUT_EDGE_DEFAULT)
    cfg["parapet"] = dict(CUT_EDGE_DEFAULT["parapet"])
    over = c.get("cutEdge", plan.get("cutEdge")) or {}
    for k, v in over.items():
        if k == "parapet" and isinstance(v, dict):
            cfg["parapet"].update(v)
        else:
            cfg[k] = v
    return cfg


def cut_edge_overrides(plan, c, slab_sid, loop):
    """Per-edge overrides for a connector cut (edge index in the loop as the builder walks it): the
    edge across the top landing, where passengers step off, carries no guard."""
    k = storey_index(plan, slab_sid)
    if k != storey_index(plan, c["to"]):
        return None
    g = escalator_geometry(plan, c)
    lp = orient(loop, False)
    o = c["origin"]
    out = {}
    for i in range(len(lp)):
        a, b = lp[i], lp[(i + 1) % len(lp)]
        mid = ((a[0] + b[0]) / 2 - o[0], (a[1] + b[1]) / 2 - o[1])
        s_mid = mid[0] * g["t"][0] + mid[1] * g["t"][1]
        d_mid = mid[0] * g["n"][0] + mid[1] * g["n"][1]
        if abs(d_mid) < 0.5 and s_mid > g["length"] - g["landing"]:
            out[str(i)] = {"parapet": {"type": "none"}}
    return out or None


def model_seams(plan, c, mod=None):
    """Distances along the connector (metres from its origin) where the stretched model's slices join.
    The model is one storey (``modelLengthM`` long, 12-step slice repeated ``periodSteps``); a unit
    that spans more storeys repeats the slice twice per extra storey."""
    mod = mod or c.get("model") or {}
    g = escalator_geometry(plan, c)
    n_extra = (g["storeysSpanned"] - 1) * 2
    if n_extra <= 0:
        return []
    step_h = ESCALATOR_DEFAULTS.get("treadPitch", 0.375) * math.cos(math.radians(g["incline"]))
    dx = int(mod.get("periodSteps", 12)) * step_h
    xa = mod.get("modelLengthM", 10.8) / 2.0 - dx / 2.0
    return [round(xa + k * dx, 4) for k in range(n_extra + 1)]


def rail_gap(plan, a, b):
    """Smallest plan distance between the outer rails of two straight connectors (m); 0 when their
    footprints overlap. Uses footprint polygons (convex quads)."""
    pa, pb = connector_footprint(plan, a), connector_footprint(plan, b)

    def seg_dist(p, q, r, s):
        best = 1e9
        for (u, v, w) in ((p, r, s), (q, r, s), (r, p, q), (s, p, q)):
            best = min(best, _pt_seg(u, v, w))
        return best

    for p in pa:
        if point_in_polygon(p, pb):
            return 0.0
    for p in pb:
        if point_in_polygon(p, pa):
            return 0.0
    d = 1e9
    for i in range(4):
        for j in range(4):
            if _seg_cross(pa[i], pa[(i + 1) % 4], pb[j], pb[(j + 1) % 4]):
                return 0.0
            d = min(d, seg_dist(pa[i], pa[(i + 1) % 4], pb[j], pb[(j + 1) % 4]))
    return d


def _pt_seg(p, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L))
    return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)


def _seg_cross(a, b, c, d):
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    return o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0


def troffer_grid(plan, room):
    """Troffer centres (x, y) of a room ceiling: a regular lattice of ``pitch`` from ``offset``,
    kept when the whole fixture lies inside the room polygon, outside ``holes`` and the
    ``exclude`` polygons. Returns [] when the ceiling has none."""
    c = room.get("ceiling") or {}
    t = c.get("troffers")
    if not t or c.get("type", "grid") == "none":
        return []
    px, py = t["pitch"]
    ox, oy = t.get("offset", [0.0, 0.0])
    sx, sy = t.get("size", [0.6096, 1.2192])
    if t.get("rotateDeg", 0) % 180 == 90:
        sx, sy = sy, sx
    x0, y0, x1, y1 = bbox2(room["polygon"])
    holes = ceiling_holes(plan, room)
    excl = [e for e in t.get("exclude", [])]
    out = []
    ix0 = int(math.floor((x0 - ox) / px)) - 1
    iy0 = int(math.floor((y0 - oy) / py)) - 1
    for i in range(ix0, int(math.ceil((x1 - ox) / px)) + 2):
        for j in range(iy0, int(math.ceil((y1 - oy) / py)) + 2):
            cx, cy = ox + i * px, oy + j * py
            corners = [(cx + a * sx / 2 + (0), cy + b * sy / 2) for a in (-1, 1) for b in (-1, 1)]
            pad = t.get("clearance", 0.15)
            corners = [(cx + a * (sx / 2 + pad), cy + b * (sy / 2 + pad)) for a in (-1, 1) for b in (-1, 1)]
            if not all(point_in_polygon(p, room["polygon"]) for p in corners):
                continue
            if any(any(point_in_polygon(p, h) for p in corners) or point_in_polygon((cx, cy), h) for h in holes + excl):
                continue
            out.append((cx, cy))
    return out


def ceiling_holes(plan, room):
    """Polygons cut out of a room ceiling: every opening of the slab above it (wells and connector
    cuts) that lies inside the room. ``ceiling.holes`` may be "auto" (default), "none", or a list of
    opening ids."""
    c = room.get("ceiling") or {}
    h = c.get("holes", "auto")
    if h == "none":
        return []
    zc = ceiling_z(plan, room)
    above = next((s for s in plan["storeys"] if s["elevation"] - s["slabThickness"] >= zc - 1e-6), None)
    if above is None:
        return []
    out = []
    for oid, poly in slab_openings(plan, above["id"]):
        if h != "auto" and oid not in h:
            continue
        if any(point_in_polygon(p, room["polygon"]) for p in poly):
            out.append(poly)
    return out


def slab_openings(plan, sid):
    """Polygons cut through the slab of storey ``sid``: wells plus automatic connector cuts."""
    out = [(w["id"], w["polygon"]) for w in plan.get("wells", []) if sid in w["storeys"]]
    for c in plan.get("connectors", []):
        ac = c.get("autoCut")
        if ac and c["kind"] in ("escalator",) and (ac is True or sid in ac):
            cut = connector_cut(plan, c, sid)
            if cut:
                out.append(("cut_" + c["id"], cut))
    return out


# ---- validation ------------------------------------------------------------------------------------
ALBEDO_WARN = (0.08, 0.85)  # floor and ceiling luminance albedo outside this is not a real surface (aged, damp carpet is about 0.1)


def finish_luminance(plan, fid, base_dir=None):
    """Luminance albedo (linear) of a finish after its ``grade``, or None when it cannot be known without files."""
    f = plan["finishes"].get(fid) or {}
    rgb = None
    if f.get("kind") == "plain":
        a = f.get("albedo")
        if isinstance(a, str) and a.startswith("#") and len(a) == 7:
            c = [int(a[i : i + 2], 16) / 255.0 for i in (1, 3, 5)]
            rgb = [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c]
        elif isinstance(a, (list, tuple)) and len(a) == 3:
            rgb = [float(v) for v in a]
    elif f.get("kind") == "maps" and base_dir:
        cj = os.path.join(base_dir, f.get("dir", ""), "colour.json")
        if os.path.isfile(cj):
            rgb = json.load(open(cj)).get("meanLinear")
    if not rgb:
        return None
    g = f.get("grade") or [1.0, 1.0, 1.0]
    r, gg, b = (rgb[i] * g[i] for i in range(3))
    return 0.2126 * r + 0.7152 * gg + 0.0722 * b


def validate(plan, base_dir=None, check_files=False):
    """Return ``(errors, warnings)`` (lists of strings). Errors make a plan unbuildable."""
    err, warn = [], []

    def need(d, key, where, kinds=None):
        if key not in d:
            err.append("%s: missing %r" % (where, key))
            return False
        if kinds and not isinstance(d[key], kinds):
            err.append("%s: %r has the wrong type" % (where, key))
            return False
        return True

    if plan.get("schemaVersion") != SCHEMA_VERSION:
        err.append("schemaVersion must be %d" % SCHEMA_VERSION)
    for key in ("name", "storeys", "finishes", "roles"):
        need(plan, key, "plan")
    if err:
        return err, warn
    ids = set()
    last = None
    for s in plan["storeys"]:
        w = "storey %s" % s.get("id")
        for k in ("id", "elevation", "slabThickness", "ceilingHeight"):
            need(s, k, w)
        if "id" in s:
            if s["id"] in ids:
                err.append("duplicate storey id %s" % s["id"])
            ids.add(s["id"])
        if "elevation" in s:
            if last is not None and s["elevation"] <= last:
                err.append("%s: storeys must rise in elevation" % w)
            last = s["elevation"]
        if s.get("slabThickness", 1) <= 0 or s.get("ceilingHeight", 1) <= 0:
            err.append("%s: thickness and ceiling height must be positive" % w)
    sids = [s["id"] for s in plan["storeys"] if "id" in s]
    if err:
        return err, warn
    for i, s in enumerate(plan["storeys"][:-1]):
        nxt = plan["storeys"][i + 1]
        clear = nxt["elevation"] - nxt["slabThickness"] - s["elevation"]
        if s["ceilingHeight"] > clear + 1e-6:
            err.append("storey %s: ceiling %.2f m is above the next soffit (%.2f m clear)" % (s["id"], s["ceilingHeight"], clear))
        if "slab" in s and polygon_area(s["slab"]["polygon"]) == 0:
            err.append("storey %s: slab polygon has no area" % s["id"])
    for fid, f in plan["finishes"].items():
        if f.get("kind") not in FINISH_KINDS:
            err.append("finish %s: kind must be one of %s" % (fid, FINISH_KINDS))
        if f.get("kind") == "maps" and check_files and base_dir:
            d = f.get("dir", "")
            if not os.path.isdir(os.path.join(base_dir, d)):
                err.append("finish %s: map folder %s not found" % (fid, d))
    for role, fid in plan["roles"].items():
        if role not in ROLES:
            warn.append("roles: unknown role %s" % role)
        if fid not in plan["finishes"]:
            err.append("roles.%s: finish %s is not defined" % (role, fid))
    seen = {}
    for role in ("floor", "ceiling"):
        if role in plan["roles"]:
            seen[plan["roles"][role]] = role
    for st in plan["storeys"]:
        if st.get("floor") in plan["finishes"]:
            seen[st["floor"]] = "floor"
    for fid, role in seen.items():
        y = finish_luminance(plan, fid, base_dir)
        if y is not None and not (ALBEDO_WARN[0] <= y <= ALBEDO_WARN[1]):
            warn.append("finish %s (%s): luminance albedo %.3f is outside %.2f-%.2f; set a plausible albedo and match photo ratios by "
                        "lighting and exposure, never by albedo" % (fid, role, y, ALBEDO_WARN[0], ALBEDO_WARN[1]))
    for role in ("floor", "wall", "ceiling", "soffit", "fascia", "column"):
        if role not in plan["roles"]:
            err.append("roles: %s is required" % role)

    def polys(poly, where, minn=3):
        if not isinstance(poly, list) or len(poly) < minn or any(len(p) != 2 for p in poly):
            err.append("%s: polygon needs %d or more [x, y] points" % (where, minn))
            return False
        return True

    def edge_check(e, where):
        p = (e or {}).get("parapet")
        if p and p.get("type", "none") not in PARAPET_TYPES:
            err.append("%s: parapet type must be one of %s" % (where, PARAPET_TYPES))

    def ref(sid, where):
        if sid not in sids:
            err.append("%s: unknown storey %s" % (where, sid))

    for s in plan["storeys"]:
        if "slab" in s and polys(s["slab"].get("polygon"), "storey %s slab" % s["id"]):
            edge_check(s["slab"].get("edge"), "storey %s slab edge" % s["id"])
    all_ids = set()

    def uniq(kind, d):
        key = (kind, d.get("id"))
        if d.get("id") is None or key in all_ids:
            err.append("%s id missing or duplicated: %r" % (kind, d.get("id")))
        all_ids.add(key)

    for r in plan.get("rooms", []):
        uniq("room", r)
        ref(r.get("storey"), "room %s" % r.get("id"))
        polys(r.get("polygon"), "room %s" % r.get("id"))
        c = r.get("ceiling") or {}
        if c.get("type", "grid") not in CEILING_TYPES:
            err.append("room %s: ceiling type must be one of %s" % (r.get("id"), CEILING_TYPES))
        t = c.get("troffers")
        if t:
            for k in ("pitch", "kelvin", "lumens"):
                if k not in t:
                    err.append("room %s troffers: missing %s" % (r.get("id"), k))
    for w in plan.get("walls", []):
        uniq("wall", w)
        ref(w.get("storey"), "wall %s" % w.get("id"))
        if "a" not in w or "b" not in w or "thickness" not in w:
            err.append("wall %s: needs a, b, thickness" % w.get("id"))
            continue
        L = math.dist(w["a"], w["b"])
        if L <= 0 or w["thickness"] <= 0:
            err.append("wall %s: zero length or thickness" % w.get("id"))
        spans = []
        for o in w.get("openings", []):
            if o["offset"] < 0 or o["offset"] + o["width"] > L + 1e-6:
                err.append("wall %s: opening outside the wall" % w["id"])
            spans.append((o["offset"], o["offset"] + o["width"]))
            if o.get("sill", 0) + o["height"] > wall_top_z(plan, w) - storey(plan, w["storey"])["elevation"] + 1e-6:
                err.append("wall %s: opening taller than the wall" % w["id"])
        spans.sort()
        for a, b in zip(spans, spans[1:]):
            if b[0] < a[1]:
                err.append("wall %s: openings overlap" % w["id"])
    for w in plan.get("wells", []):
        uniq("well", w)
        if not w.get("storeys"):
            err.append("well %s: storeys is empty" % w.get("id"))
        for sid in w.get("storeys", []):
            ref(sid, "well %s" % w.get("id"))
            if sid in sids and storey_index(plan, sid) == 0:
                err.append("well %s: cannot cut the lowest slab %s" % (w["id"], sid))
        polys(w.get("polygon"), "well %s" % w.get("id"))
        edge_check(w.get("edge"), "well %s" % w.get("id"))
        for k, e in (w.get("edges") or {}).items():
            edge_check(e, "well %s edge %s" % (w["id"], k))
            if not k.isdigit() or int(k) >= len(w.get("polygon", [])):
                err.append("well %s: edge index %s out of range" % (w["id"], k))
    for c in plan.get("columns", []):
        uniq("column", c)
        ref(c.get("from"), "column %s" % c.get("id"))
        ref(c.get("to"), "column %s" % c.get("id"))
        if c.get("shape", "rect") == "round" and "diameter" not in c:
            err.append("column %s: round needs diameter" % c["id"])
        if c.get("shape", "rect") == "rect" and "size" not in c:
            err.append("column %s: rect needs size [w, d]" % c["id"])
    escalators = []
    for c in plan.get("connectors", []):
        uniq("connector", c)
        if c.get("kind") not in CONNECTOR_KINDS:
            err.append("connector %s: kind must be one of %s" % (c.get("id"), CONNECTOR_KINDS))
            continue
        ref(c.get("from"), "connector %s" % c["id"])
        ref(c.get("to"), "connector %s" % c["id"])
        if "from" in c and "to" in c and c["from"] in sids and c["to"] in sids:
            if storey_index(plan, c["to"]) <= storey_index(plan, c["from"]):
                err.append("connector %s: 'to' must be above 'from' (travel direction is a separate field)" % c["id"])
        if c["kind"] == "escalator":
            for k in ("origin", "heading", "direction"):
                need(c, k, "connector %s" % c["id"])
            if c.get("direction") not in ("up", "down"):
                err.append("connector %s: direction must be up or down" % c["id"])
            escalators.append(c)
        if c["kind"] == "stair":
            f = c.get("form")
            if f not in STAIR_FORMS:
                err.append("connector %s: stair form must be one of %s" % (c["id"], STAIR_FORMS))
            if f == "spiral" and "newelDiameter" not in c:
                err.append("connector %s: spiral needs newelDiameter" % c["id"])
            if f == "helical" and "voidRadius" not in c:
                err.append("connector %s: helical needs voidRadius" % c["id"])
            if f in ("spiral", "helical") and "centre" not in c:
                err.append("connector %s: %s needs centre" % (c["id"], f))
            if f == "straight":
                for k in ("origin", "heading"):
                    need(c, k, "connector %s" % c["id"])
        if c["kind"] == "model" and "fbx" not in c:
            err.append("connector %s: model needs fbx" % c["id"])
    # escalator group rules (owner, 2026-12-15)
    for i, a in enumerate(escalators):
        for b in escalators[i + 1:]:
            if not all(k in x for x in (a, b) for k in ("origin", "heading", "from", "to")):
                continue
            gap = rail_gap(plan, a, b)
            if gap >= 20.0:
                continue  # far apart: unrelated
            same = a.get("direction") == b.get("direction")
            if same and a["from"] == b["from"] and a["to"] == b["to"]:
                err.append("escalators %s and %s run the same way over the same range" % (a["id"], b["id"]))
            elif same and (a["from"] == b["from"] or a["to"] == b["to"]):
                err.append("escalators %s and %s run the same way and share an end storey" % (a["id"], b["id"]))
            if same and gap < MIN_RAIL_GAP_M - 1e-6:
                err.append("escalators %s and %s: %.2f m between outer rails, need at least %.2f m (no hopping across)" % (a["id"], b["id"], gap, MIN_RAIL_GAP_M))
    for f in plan.get("fixtures", []):
        uniq("fixture", f)
        ref(f.get("storey"), "fixture %s" % f.get("id"))
    # wells must cover connector cuts (warning only: a connector may sit in an open hall)
    for c in plan.get("connectors", []):
        if c.get("kind") != "escalator" or "from" not in c:
            continue
        for k in range(storey_index(plan, c["from"]) + 1, storey_index(plan, c["to"]) + 1):
            sid = plan["storeys"][k]["id"]
            cut = connector_cut(plan, c, sid)
            opens = [p for _i, p in slab_openings(plan, sid)]
            # on the storey the connector lands on, only the low end of the cut must be open (the high end is the landing)
            probe = [cut[0], cut[3]] if (cut and k == storey_index(plan, c["to"])) else cut
            slab_poly = (plan["storeys"][k].get("slab") or {}).get("polygon")
            if cut and slab_poly and not any(point_in_polygon(q, slab_poly) for q in probe):
                continue  # the slab itself stops short of the connector: nothing to cut
            if cut and not any(all(point_in_polygon(q, o) or _near_edge(q, o) for q in probe) for o in opens):
                warn.append("connector %s crosses slab %s outside any opening (set autoCut or add a well)" % (c["id"], sid))
    # every free edge of a floor cut is guarded: a connector's own cut (autoCut) gets a glass guard
    # of at least GUARD_HEIGHT_M, a fascia and a soffit; a plan that switches it off is an error
    for c in plan.get("connectors", []):
        if c.get("kind") != "escalator" or not c.get("autoCut"):
            continue
        par = cut_edge_config(plan, c).get("parapet") or {}
        if par.get("type", "none") == "none":
            err.append("connector %s: its floor cut has a free edge with no guard (cutEdge.parapet)" % c["id"])
        elif par.get("height", GUARD_HEIGHT_M) < GUARD_HEIGHT_M - 1e-9:
            err.append("connector %s: cut guard %.2f m is lower than %.1f m" % (c["id"], par["height"], GUARD_HEIGHT_M))
        if cut_edge_config(plan, c).get("fasciaDepth", 0.0) <= 0:
            err.append("connector %s: cut edge has no fascia (fasciaDepth)" % c["id"])
    return err, warn


def check(plan, **kw):
    err, warn = validate(plan, **kw)
    if err:
        raise PlanError("; ".join(err))
    return warn


def describe():
    return {"doc": __doc__, "roles": ROLES, "parapetTypes": PARAPET_TYPES, "ceilingTypes": CEILING_TYPES,
            "connectorKinds": CONNECTOR_KINDS, "stairForms": STAIR_FORMS, "finishKinds": FINISH_KINDS,
            "minRailGapM": MIN_RAIL_GAP_M, "escalatorDefaults": ESCALATOR_DEFAULTS}


# ---- 2D helpers ------------------------------------------------------------------------------------
def orient(poly, ccw=True):
    """The polygon wound counter-clockwise (ccw=True) or clockwise."""
    if (polygon_area(poly) > 0) == ccw:
        return [list(p) for p in poly]
    return [list(p) for p in reversed(poly)]


def edge_unit(poly, i):
    a, b = poly[i], poly[(i + 1) % len(poly)]
    L = math.dist(a, b)
    return ((b[0] - a[0]) / L, (b[1] - a[1]) / L, L)


def inset_polygon(poly, d, material_left=True):
    """Offset every edge by ``d`` toward its left (material side of a counter-clockwise outline or a
    clockwise hole) and intersect neighbours (mitre). Returns the new points, same order and count."""
    n = len(poly)
    lines = []
    for i in range(n):
        ux, uy, _L = edge_unit(poly, i)
        nx, ny = (-uy, ux) if material_left else (uy, -ux)
        p = poly[i]
        lines.append(((p[0] + nx * d, p[1] + ny * d), (ux, uy)))
    out = []
    for i in range(n):
        (p0, d0), (p1, d1) = lines[i - 1], lines[i]
        det = d0[0] * (-d1[1]) - d0[1] * (-d1[0])
        if abs(det) < 1e-9:
            out.append([p1[0], p1[1]])
            continue
        rx, ry = p1[0] - p0[0], p1[1] - p0[1]
        t = (rx * (-d1[1]) - ry * (-d1[0])) / det
        out.append([p0[0] + d0[0] * t, p0[1] + d0[1] * t])
    return out


def wall_pieces(L, openings, height):
    """Solid boxes of a wall as (s0, s1, z0, z1) in wall-local metres: full-height piers between
    openings, plus sill and lintel pieces over each opening."""
    ops = sorted(openings, key=lambda o: o["offset"])
    out = []
    cur = 0.0
    for o in ops:
        if o["offset"] > cur + 1e-6:
            out.append((cur, o["offset"], 0.0, height))
        s0, s1 = o["offset"], o["offset"] + o["width"]
        sill, top = o.get("sill", 0.0), o.get("sill", 0.0) + o["height"]
        if sill > 1e-6:
            out.append((s0, s1, 0.0, sill))
        if top < height - 1e-6:
            out.append((s0, s1, top, height))
        cur = s1
    if cur < L - 1e-6:
        out.append((cur, L, 0.0, height))
    return out


def _near_edge(pt, poly, tol=1e-6):
    return any(_pt_seg(pt, poly[i], poly[(i + 1) % len(poly)]) < tol for i in range(len(poly)))
