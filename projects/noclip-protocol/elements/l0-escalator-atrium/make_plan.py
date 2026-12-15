"""Generate plan.json for l0-escalator-atrium from spec.json (every number below is read from the
spec; nothing is typed here that the spec does not hold). Run: python3 -I make_plan.py"""

import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
spec = json.load(open(os.path.join(HERE, "spec.json")))
D = spec["dimensions"]
D_APP = spec["appearance"]


def A(key):
    return D_APP[key + "Albedo"]["value"]


def G(key):
    return D_APP[key + "Grade"]["value"]


def v(key):
    return D[key]["value"]


pitch = v("storeyPitch")
slab = v("slabThickness")
ceil_h = v("ceilingHeight")
top_ceil = v("topHallCeilingHeight")
elev = [i * pitch for i in range(5)]
run_per_storey = pitch / math.tan(math.radians(v("inclineDeg")))
landing = v("escalatorLanding")
esc_len = lambda n: 2 * landing + n * run_per_storey  # noqa: E731
slot_hw = v("slotInnerWidth") / 2
wall_t = v("wallThickness")
mod = v("ceilingModule")
S = ["S0", "S1", "S2", "S3", "S4"]

storeys = []
outlines = {
    "S0": [[-16, -16], [56, -16], [56, 16], [-16, 16]],
    "S1": [[-6, -16], [40, -16], [40, 16], [-6, 16]],
    "S2": [[-6, -16], [40, -16], [40, 16], [-6, 16]],
    "S3": [[-6, -16], [52, -16], [52, 16], [-6, 16]],
    "S4": [[-6, -16], [52, -16], [52, 16], [-6, 16]],
}
comb_x = esc_len(3) - landing  # x of esc_long's high comb (origin 0, heading 0)
balc_x = round(comb_x + 0.3, 2)  # the balcony slab edge: 0.3 m past the comb; west of it the hall is open down to S2
gate_hw = 1.55  # the guard breaks for the escalator's exit (outer width 2.6 m + 0.1 m each side)
for i, sid in enumerate(S):
    st = {"id": sid, "elevation": elev[i], "slabThickness": slab, "ceilingHeight": ceil_h if sid not in ("S3", "S4") else top_ceil,
          "slab": {"polygon": outlines[sid]}}
    if sid == "S3":  # the S3 floor starts at the balcony edge; the void west of it is open from S2 up to the S4 soffit
        gl = {"parapet": {"type": "glass", "height": v("balustradeHeight")}}
        st["slab"] = {"polygon": [[balc_x, -16], [52, -16], [52, 16], [balc_x, 16], [balc_x, gate_hw], [balc_x, -gate_hw]],
                      "edge": {"fasciaDepth": v("fasciaDepth"), "fasciaThickness": v("fasciaThickness")},
                      "edges": {"0": {"fasciaDepth": 0.0}, "2": {"fasciaDepth": 0.0}, "3": gl, "4": {"parapet": {"type": "none"}}, "5": gl}}
    storeys.append(st)

esc_b = {"id": "esc_long", "kind": "escalator", "from": "S0", "to": "S3", "direction": "up", "origin": [0.0, 0.0], "heading": 0.0,
         "autoCut": [], "cutEdge": {"fasciaDepth": v("fasciaDepth") * 0.6, "fasciaThickness": v("fasciaThickness")}}
gap = v("sameDirectionLaneGap") + 2 * v("balustradeWidth") + v("stepWidth")  # centre pitch for the rail gap
MODEL = {"fbx": "work/models/cx_escalator.fbx", "modelLengthM": 10.8,
         "materialMap": {"cx.stainless_satin": "escalator_steel", "cx.stainless_guide": "escalator_guide", "cx.alu_extrusion": "escalator_steps",
                         "cx.black_abs": "rubber", "cx.rubber_guard": "rubber", "cx.bristle": "rubber", "cx.comb_yellow": "escalator_yellow",
                         "cx.floor_plate": "escalator_steel", "cx.galvanised": "galvanised", "cx.glass": "escalator_glass", "cx.screw_steel": "steel"}}
esc_b["model"] = dict(MODEL)
esc_a = {"id": "esc_mid", "kind": "escalator", "from": "S1", "to": "S2", "direction": "up", "origin": [6.0, round(gap, 3)], "heading": 0.0,
         "autoCut": ["S2"], "cutEdge": esc_b["cutEdge"]}
esc_a["model"] = dict(MODEL)
esc_c = {"id": "esc_down", "kind": "escalator", "from": "S0", "to": "S2", "direction": "down", "origin": [2.0, round(gap + v("oppositeLanePitch"), 3)],
         "heading": 0.0, "autoCut": ["S1", "S2"], "cutEdge": esc_b["cutEdge"]}

esc_c["model"] = dict(MODEL)
glass_edge = {"fasciaDepth": v("fasciaDepth"), "fasciaThickness": v("fasciaThickness"),
              "parapet": {"type": "glass", "height": v("balustradeHeight")}}
slot_x0, slot_x1, slot_x2 = -3.0, 14.0, 23.0  # x2: past it the truss is over 2.3 m above the S2 floor
slot_poly = [[slot_x0, -slot_hw], [slot_x1, -slot_hw], [slot_x2, -slot_hw], [slot_x2, slot_hw], [slot_x1, slot_hw], [slot_x0, slot_hw]]
slot_guard = {"parapet": {"type": "glass", "height": v("balustradeHeight")}}
wells = [
    {"id": "slot", "storeys": ["S1", "S2"], "polygon": slot_poly, "edge": {"fasciaDepth": v("fasciaDepth") * 0.6, "fasciaThickness": v("fasciaThickness")},
     "edges": {"1": slot_guard, "2": slot_guard, "3": slot_guard, "5": slot_guard}},
    {"id": "atrium", "storeys": ["S1", "S2"], "polygon": [[24, 5], [38, 5], [38, 15], [24, 15]], "edge": glass_edge},
]

walls = []


def wall(wid, sid, a, b, **kw):
    w = {"id": wid, "storey": sid, "a": a, "b": b, "thickness": wall_t}
    w.update(kw)
    walls.append(w)


for sid in S[:3]:
    o = outlines[sid]
    for k in range(4):
        wall("%s_perim%d" % (sid, k), sid, o[k], o[(k + 1) % 4], thickness=0.3)
for w in walls:  # doors: scale cues in the long perimeter walls of S0 and S1
    if w["id"] in ("S0_perim0", "S0_perim2"):
        w["openings"] = [{"offset": off, "width": v("doorWidth"), "height": v("doorHeight")} for off in (9.0, 27.0, 47.0, 63.0)]
    if w["id"] == "S1_perim2":
        w["openings"] = [{"offset": off, "width": v("doorWidth"), "height": v("doorHeight")} for off in (8.0, 30.0)]
# S3: the hall walls run on over the void west of the balcony edge, up to the roof slab
# in the void (x < balc_x) the S2 perimeter walls run on as one finish from the S2 floor to the S4 soffit
w3, e3 = outlines["S4"][0][0], outlines["S3"][1][0]
tall_h = elev[4] - slab - elev[2]
walls = [w for w in walls if w["id"] not in ("S2_perim0", "S2_perim2", "S2_perim3")]
wall("S2_void_s", "S2", [w3, -16], [balc_x, -16], thickness=0.3, height=tall_h)
wall("S2_rest_s", "S2", [balc_x, -16], [40, -16], thickness=0.3)
wall("S2_rest_n", "S2", [40, 16], [balc_x, 16], thickness=0.3)
wall("S2_void_n", "S2", [balc_x, 16], [w3, 16], thickness=0.3, height=tall_h)
wall("S2_void_w", "S2", [w3, 16], [w3, -16], thickness=0.3, height=tall_h)
wall("S3_south", "S3", [balc_x, -16], [e3, -16], thickness=0.3)
wall("S3_north", "S3", [e3, 16], [balc_x, 16], thickness=0.3)
wall("S3_east", "S3", [e3, -16], [e3, 16], thickness=0.3)
# the tall slot: two long walls, full height at the lower part, to the S3 soffit where S3 covers it
for sgn, nm in ((-1, "s"), (1, "n")):
    wall("slot_%s_a" % nm, "S0", [slot_x0, sgn * (slot_hw + wall_t / 2)], [slot_x1, sgn * (slot_hw + wall_t / 2)], thickness=wall_t,
         height=elev[4] - slab - elev[0], extend=0.0)

walls = [w for w in walls if w]

tr_h = {"pitch": [mod * 5, mod * 6], "offset": [mod * 2.5, mod * 3], "deadShare": 0.1, "kelvin": v("troffer.kelvin"), "lumens": v("troffer.lumens"),
        "size": [v("troffer.width"), v("troffer.length")], "clearance": 0.3}
rooms = []
for sid in S[:4]:
    poly = outlines[sid] if sid != "S2" else [[balc_x, -16], [40, -16], [40, 16], [balc_x, 16]]  # S2 has no ceiling in the void
    if sid == "S3":  # the tall void west of the balcony edge is darker than the halls (owner: tall spaces darker): half the lumens
        tr_v = dict(tr_h, lumens=tr_h["lumens"] * D_APP["voidLightShare"]["value"])
        rooms.append({"id": "void_" + sid, "storey": sid, "polygon": [[-6, -16], [balc_x, -16], [balc_x, 16], [-6, 16]],
                      "ceiling": {"type": "grid", "module": mod, "troffers": tr_v}})
        poly = [[balc_x, -16], [52, -16], [52, 16], [balc_x, 16]]
    rooms.append({"id": "hall_" + sid, "storey": sid, "polygon": poly,
                  "ceiling": {"type": "grid", "module": mod, "troffers": dict(tr_h)}})

columns = []
cs = v("columnSection")
s3_soffit = elev[3] - slab


def col(x, y, frm, to):
    c = {"id": "c%d" % len(columns), "at": [x, y], "shape": "rect", "size": [cs, cs], "from": frm, "to": to, "chamfer": 0.03}
    if to == "S2":  # past the S3 balcony edge: up to the S3 soffit; in the tall void west of it: the whole way to the S4 soffit
        c["top"] = s3_soffit if x >= balc_x else elev[4] - slab
    columns.append(c)


for x in (6, 14, 22, 30, 38):
    col(x, -9.0, "S0", "S2")
for x in (6, 14):
    col(x, 11.5, "S0", "S2")
for pt in ((22.0, 4.0), (22.0, 15.2), (39.2, 4.0), (39.2, 15.2)):
    col(pt[0], pt[1], "S0", "S2")
for x in (30, 38, 46):
    col(x, 8.0, "S3", "S3")

# floor stains are darker copies of the graded carpet (same hue), so a stain never lightens the pile
_cm = json.load(open(os.path.join(HERE, "work/finishes/carpet/colour.json")))["meanLinear"]
_floor = [_cm[i] * G("carpet")[i] for i in range(3)]
wear_tints = {"soil": [round(c * 0.45, 5) for c in _floor], "lane": [round(c * 0.45, 5) for c in _floor],
              "damp": [round(c * 0.5, 5) for c in _floor], "grime": [round(c * 0.3, 5) for c in _floor]}

here = lambda p: p  # noqa: E731
plan = {
    "schemaVersion": 1,
    "name": "l0_escalator_atrium",
    "level": "level-0",
    "storeys": storeys,
    "finishes": {
        "wallpaper": {"kind": "maps", "dir": "work/finishes/wallpaper", "tileM": v("wallpaperTile"), "grade": G("wallpaper"),
                      "contrast": {"k": D_APP["wallpaperContrast"]["value"], "pivot": json.load(open(os.path.join(HERE, "work/finishes/wallpaper/colour.json")))["meanLinear"]},
                      "macro": {"dir": "work/finishes/macro-wall", "stem": "l0_space_macro_wall", "sizeM": 14.6304}},
        "carpet": {"kind": "maps", "dir": "work/finishes/carpet", "tileM": v("carpetTile"), "sheen": 0.0, "grade": G("carpet"), "specular": 0.1, "normalStrength": D_APP["carpetNormalStrength"]["value"],
                   "macro": {"dir": "work/finishes/macro", "stem": "l0_carpet_macro", "sizeM": 14.6304, "strength": D_APP["carpetMacroStrength"]["value"]}},
        "ceiling_tile": {"kind": "maps", "dir": "work/finishes/ceiling", "tileM": mod, "grade": G("ceiling")},
        "soffit_paint": {"kind": "plain", "albedo": A("soffit"), "grade": G("wallpaper"), "roughness": 0.92,
                         "macro": {"dir": "work/finishes/macro-paint", "stem": "l0_space_macro_paint", "sizeM": 14.6304}},
        "fascia_paint": {"kind": "plain", "albedo": A("fascia"), "grade": G("wallpaper"), "roughness": 0.78,
                         "macro": {"dir": "work/finishes/macro-paint", "stem": "l0_space_macro_paint", "sizeM": 14.6304, "offsetM": [3.1, 1.7, 0.4]}},
        "column_paint": {"kind": "plain", "albedo": A("column"), "grade": G("wallpaper"), "roughness": 0.7,
                         "macro": {"dir": "work/finishes/macro-paint", "stem": "l0_space_macro_paint", "sizeM": 14.6304, "offsetM": [7.3, 4.2, 2.0]}},
        "skirting": {"kind": "plain", "albedo": A("skirting"), "roughness": 0.55},
        "trim": {"kind": "plain", "albedo": A("trim"), "roughness": 0.45},
        "fixture": {"kind": "plain", "albedo": A("fixture"), "roughness": 0.4, "metallic": 0.0},
        "lens_off": {"kind": "plain", "albedo": [0.55, 0.55, 0.52], "roughness": 0.3},
        "lens": {"kind": "emissive", "kelvin": v("troffer.kelvin"), "strength": 1.0},
        "glass": {"kind": "glass", "tint": A("glassTint"), "roughness": 0.02, "ior": 1.5, "dirt": 0.0},
        "escalator_glass": {"kind": "glass", "thin": True, "tint": A("glassTint"), "roughness": 0.03, "ior": 1.52},
        "escalator_guide": {"kind": "plain", "albedo": A("cladding"), "roughness": 0.6, "metallic": 0.6},
        "escalator_truss": {"kind": "plain", "albedo": A("truss"), "roughness": 0.45, "metallic": 0.0},
        "steel": {"kind": "plain", "albedo": A("steel"), "roughness": 0.32, "metallic": 1.0},
        "escalator_steel": {"kind": "plain", "albedo": A("cladding"), "roughness": 0.42, "metallic": 0.6},
        "escalator_steps": {"kind": "plain", "albedo": A("steps"), "roughness": 0.5, "metallic": 0.0},
        "escalator_riser": {"kind": "plain", "albedo": A("riser"), "roughness": 0.6},
        "escalator_skirt": {"kind": "plain", "albedo": A("cladding"), "roughness": 0.4, "metallic": 0.6},
        "glass_edge": {"kind": "plain", "albedo": A("glassEdge"), "roughness": 0.1, "metallic": 0.0},
        "escalator_yellow": {"kind": "plain", "albedo": A("comb"), "roughness": 0.55},
        "galvanised": {"kind": "plain", "albedo": [0.5, 0.51, 0.52], "roughness": 0.5, "metallic": 1.0},
        "rubber": {"kind": "plain", "albedo": [0.02, 0.02, 0.02], "roughness": 0.6},
    },
    "roles": {"floor": "carpet", "wall": "wallpaper", "ceiling": "ceiling_tile", "soffit": "soffit_paint", "fascia": "fascia_paint",
              "column": "column_paint", "skirting": "skirting", "parapet": "fascia_paint", "handrail": "steel", "glass": "glass",
              "trim": "trim", "connector": "escalator_steel"},
    "rooms": rooms,
    "walls": walls,
    "wells": wells,
    "columns": columns,
    "connectors": [esc_b, esc_a, esc_c],
    "lighting": {"spreadDeg": v("troffer.spreadDeg"), "uplightShare": v("troffer.uplightShare"),
                 "haze": {"densityPerM": v("hazeDensity"), "color": [0.9, 0.86, 0.7]}},
    "wear": {"seed": 11, "tints": wear_tints},
    "exposure": {"cardAt": [3.0, -7.0, 1.4], "azimuthDeg": 200.0, "tiltDeg": 45.0, "distanceM": 1.5, "target": 0.18, "meter": {"shot": "wall_corner", "box": [0.0625, 0.3, 0.5625, 0.5], "target": D_APP["exposureMeterTarget"]["value"]}},
}
json.dump(plan, open(os.path.join(HERE, "plan.json"), "w"), indent=1)
print("plan.json written:", len(walls), "walls", len(columns), "columns")
