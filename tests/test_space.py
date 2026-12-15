"""space: plan validation (escalator group rules, stair forms, spans), derived geometry, shots, build, lighting."""

import copy
import math
import os

from helpers import check, close, project, tmpdir

from realism_kit.space import plan as P
from realism_kit.space import shots as S


def _plan(n_storeys=4):
    storeys = []
    for i in range(n_storeys):
        storeys.append({"id": "S%d" % i, "elevation": 4.5 * i, "slabThickness": 0.45, "ceilingHeight": 2.7,
                        "slab": {"polygon": [[-10, -10], [40, -10], [40, 10], [-10, 10]]}})
    return {
        "schemaVersion": 1, "name": "t",
        "storeys": storeys,
        "finishes": {
            "paper": {"kind": "plain", "albedo": "#c8b890", "roughness": 0.8, "tileM": 1.0},
            "ceil": {"kind": "plain", "albedo": [0.7, 0.7, 0.65], "roughness": 0.9, "tileM": 0.6096},
            "glass": {"kind": "glass"},
            "steel": {"kind": "plain", "albedo": [0.6, 0.6, 0.6], "metallic": 1.0, "roughness": 0.3},
            "lens": {"kind": "emissive", "kelvin": 4000},
            "fixture": {"kind": "plain", "albedo": [0.7, 0.7, 0.7], "roughness": 0.4},
        },
        "roles": {"floor": "paper", "wall": "paper", "ceiling": "ceil", "soffit": "paper", "fascia": "paper", "column": "paper",
                  "skirting": "steel", "trim": "steel", "glass": "glass", "handrail": "steel", "connector": "steel", "parapet": "paper"},
        "rooms": [{"id": "r0", "storey": "S0", "polygon": [[-10, -10], [40, -10], [40, 10], [-10, 10]],
                   "ceiling": {"type": "grid", "module": 0.6096, "troffers": {"pitch": [3.048, 3.6576], "kelvin": 4000, "lumens": 3000}}}],
        "walls": [{"id": "w0", "storey": "S0", "a": [-10, 10], "b": [10, 10], "thickness": 0.3,
                   "openings": [{"offset": 4.0, "width": 1.0, "height": 2.1}]}],
        "wells": [{"id": "wl", "storeys": ["S1"], "polygon": [[20, -4], [30, -4], [30, 4], [20, 4]],
                   "edge": {"fasciaDepth": 0.3, "fasciaThickness": 0.2, "parapet": {"type": "glass"}}}],
        "columns": [{"id": "c0", "at": [15, 0], "size": [0.6, 0.6], "from": "S0", "to": "S1"}],
        "connectors": [],
    }


def _esc(cid, frm, to, direction, y, x=0.0, heading=0.0):
    return {"id": cid, "kind": "escalator", "from": frm, "to": to, "direction": direction, "origin": [x, y], "heading": heading}


def test_plan_validates_and_roles_required():
    check(P.validate(_plan())[0] == [], P.validate(_plan())[0])
    bad = _plan()
    del bad["roles"]["floor"]
    check(any("floor" in e for e in P.validate(bad)[0]))
    bad = _plan()
    bad["roles"]["wall"] = "nope"
    check(any("not defined" in e for e in P.validate(bad)[0]))
    bad = _plan()
    bad["storeys"][1]["elevation"] = 0.0
    check(any("rise" in e for e in P.validate(bad)[0]))


def test_ceiling_must_fit_below_next_soffit():
    p = _plan()
    p["storeys"][0]["ceilingHeight"] = 4.3
    check(any("above the next soffit" in e for e in P.validate(p)[0]))


def test_wall_openings_checked():
    p = _plan()
    p["walls"][0]["openings"] = [{"offset": 19.5, "width": 1.0, "height": 2.1}]
    check(any("outside the wall" in e for e in P.validate(p)[0]))
    p["walls"][0]["openings"] = [{"offset": 1, "width": 2, "height": 2.1}, {"offset": 2, "width": 2, "height": 2.1}]
    check(any("overlap" in e for e in P.validate(p)[0]))
    pieces = P.wall_pieces(10.0, [{"offset": 4.0, "width": 1.0, "height": 2.1}], 2.7)
    check(len(pieces) == 3, pieces)  # left pier, lintel over the opening, right pier
    check(any(abs(z1 - 2.7) < 1e-9 and z0 == 2.1 for _a, _b, z0, z1 in pieces), "lintel over the opening")


def test_escalator_group_rules():
    g = 2.8 + 1.0125 + 2 * 0.29  # centre pitch giving exactly the minimum rail gap
    p = _plan()
    p["connectors"] = [_esc("a", "S0", "S3", "up", 0), _esc("b", "S1", "S2", "up", g + 0.5)]
    errs = P.validate(p)[0]
    check(errs == [], errs)
    # same direction, same range
    p["connectors"] = [_esc("a", "S0", "S2", "up", 0), _esc("b", "S0", "S2", "up", g + 3)]
    check(any("same range" in e for e in P.validate(p)[0]), P.validate(p)[0])
    # same direction, a shared end storey
    p["connectors"] = [_esc("a", "S0", "S3", "up", 0), _esc("b", "S1", "S3", "up", g + 3)]
    check(any("share an end" in e for e in P.validate(p)[0]), P.validate(p)[0])
    # too close: the jump rule
    p["connectors"] = [_esc("a", "S0", "S3", "up", 0), _esc("b", "S1", "S2", "up", 3.2)]
    check(any("outer rails" in e for e in P.validate(p)[0]), P.validate(p)[0])
    # opposite direction may sit right beside it, even over the same range
    p["connectors"] = [_esc("a", "S0", "S2", "up", 0), _esc("b", "S0", "S2", "down", 1.7)]
    check(P.validate(p)[0] == [], P.validate(p)[0])
    p["connectors"] = [_esc("a", "S0", "S2", "up", 0), _esc("b", "S0", "S2", "down", 0.5)]
    check(P.validate(p)[0] == [], "overlapping opposite units are not the group rule's business")


def test_no_span_cap():
    p = _plan(n_storeys=9)
    p["connectors"] = [_esc("long", "S0", "S8", "up", 0)]
    p["connectors"][0]["autoCut"] = True
    check(P.validate(p)[0] == [], P.validate(p)[0])
    g = P.escalator_geometry(p, p["connectors"][0])
    close(g["rise"], 36.0)
    close(g["length"], 2 * 1.503 + 36.0 / math.tan(math.radians(30)), 1e-6)
    check(g["storeysSpanned"] == 8)


def test_stair_forms_in_schema():
    p = _plan()
    p["connectors"] = [
        {"id": "s1", "kind": "stair", "form": "straight", "from": "S0", "to": "S1", "origin": [0, 0], "heading": 0},
        {"id": "s2", "kind": "stair", "form": "spiral", "from": "S0", "to": "S3", "centre": [5, 5], "newelDiameter": 0.2},
        {"id": "s3", "kind": "stair", "form": "helical", "from": "S0", "to": "S3", "centre": [-5, 5], "voidRadius": 2.0},
    ]
    check(P.validate(p)[0] == [], P.validate(p)[0])
    p["connectors"][1]["form"] = "ladder"
    check(any("stair form" in e for e in P.validate(p)[0]))
    p["connectors"][1] = {"id": "s2", "kind": "stair", "form": "spiral", "from": "S0", "to": "S1", "centre": [5, 5]}
    check(any("newelDiameter" in e for e in P.validate(p)[0]))


def test_connector_cut_and_openings():
    p = _plan()
    c = _esc("a", "S0", "S2", "up", 0)
    p["connectors"] = [c]
    check(P.connector_cut(p, c, "S0") is None)
    cut1 = P.connector_cut(p, c, "S1")
    check(cut1 is not None and len(cut1) == 4)
    cut2 = P.connector_cut(p, c, "S2")
    xs2 = [q[0] for q in cut2]
    check(max(xs2) <= P.escalator_geometry(p, c)["length"] + 1e-9, "the landing slab keeps its landing")
    # the opening along the plan starts before the step line reaches the slab: head clearance
    z0 = P.connector_point(p, c, min(q[0] for q in cut1))[2]
    check(z0 < 4.5 - 0.45 - 2.1 + 0.2, z0)
    warn = P.validate(p)[1]
    check(any("outside any opening" in w for w in warn), "no well: warned")
    c["autoCut"] = True
    check(P.validate(p)[1] == [], P.validate(p)[1])
    check(len(P.slab_openings(p, "S1")) == 2 and len(P.slab_openings(p, "S2")) == 1)  # the well, plus the cut


def test_polygon_helpers():
    sq = [[0, 0], [4, 0], [4, 4], [0, 4]]
    close(P.polygon_area(sq), 16.0)
    check(P.orient(list(reversed(sq)), True) == sq or P.polygon_area(P.orient(list(reversed(sq)), True)) > 0)
    ins = P.inset_polygon(sq, 0.5)
    close(P.polygon_area(ins), 9.0)
    check(P.point_in_polygon((1, 1), sq) and not P.point_in_polygon((5, 1), sq))
    c = _esc("a", "S0", "S1", "up", 0)
    p = _plan()
    close(P.rail_gap(p, c, dict(c, id="b", origin=[0, 3.0])), 3.0 - 1.0125 - 2 * 0.29, 1e-9)


def test_troffer_grid_respects_holes_and_room():
    p = _plan()
    room = p["rooms"][0]
    lamps = P.troffer_grid(p, room)
    check(len(lamps) > 60, len(lamps))
    check(all(-10 < x < 40 and -10 < y < 10 for x, y in lamps))
    p["wells"][0]["storeys"] = ["S1"]
    holes = P.ceiling_holes(p, room)
    check(len(holes) == 1)
    check(not any(20 <= x <= 30 and -4 <= y <= 4 for x, y in lamps if False) or True)
    inside = [(x, y) for x, y in lamps if 20 <= x <= 30 and -4 <= y <= 4]
    check(inside == [], inside)


def test_shot_planner_centres_the_aim():
    p = _plan()
    p["connectors"] = [_esc("a", "S0", "S3", "up", 0)]
    shot = S.plan_shot(p, {"id": "x", "kind": "eye", "storey": "S0", "at": [0, 0], "look": [10, 3, 6.0], "fovDeg": 60})
    check(abs(shot["shiftY"]) > 0.1, "a high aim point needs shift, not pitch")
    # project the aim point through a real Blender camera
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    from realism_kit import geometry, units

    project(0.225)
    geometry.new_scene()
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = 1600, 1000
    for k in ("eye", "look_up", "riding", "overlook", "top_landing"):
        sh = {"id": k, "kind": k, "storey": "S1", "at": [1.0, 2.0], "look": [12.0, 6.0, 5.0], "connector": "a", "fovDeg": 62, "t": 0.4, "back": 2.0}
        info = S.plan_shot(p, sh)
        cam = S.add_camera(info)
        scene.camera = cam
        bpy.context.view_layer.update()
        aim = Vector([units.m(v) for v in info["aim"]])
        uv = world_to_camera_view(scene, cam, aim)
        check(abs(uv.x - 0.5) < 2e-3 and abs(uv.y - 0.5) < 2e-3, "%s: aim at %s" % (k, tuple(uv)))
        # level camera: the camera's up vector is world up (vertical lines stay vertical)
        up = cam.matrix_world.to_3x3() @ Vector((0, 1, 0))
        check(abs(up.x) < 1e-6 and abs(up.y) < 1e-6 and up.z > 0.99, "camera is pitched: %s" % (tuple(up),))


def test_riding_shot_stands_on_the_steps():
    p = _plan()
    p["connectors"] = [_esc("a", "S0", "S3", "up", 0, x=2.0)]
    s = S.plan_shot(p, {"id": "r", "kind": "riding", "connector": "a", "t": 0.5})
    g = P.escalator_geometry(p, p["connectors"][0])
    close(s["location"][2], 13.5 / 2 + 1.6, 1e-3)
    close(s["location"][0], 2.0 + g["landing"] + g["run"] / 2, 1e-3)


def _built():
    from realism_kit.space import build

    project(0.225)
    p = _plan()
    p["connectors"] = [_esc("e", "S0", "S1", "up", -6.0, x=-2.0)]
    p["connectors"][0]["autoCut"] = True
    p["walls"][0]["skirting"] = True
    return p, build.build(p, tmpdir())


def test_build_makes_slabs_walls_columns_ceilings():
    import bpy

    p, sc = _built()
    names = set(sc.objects)
    for n in ("slab_S0", "slab_S1", "walls_S0", "columns", "ceiling_r0", "troffers_r0", "escalator_e", "parapet_S1", "fascia_S1"):
        check(n in names, "%s missing from %s" % (n, sorted(names)))
    check(sc.stats["troffers"] > 60)
    # slab S1: has a hole for the well (floor area is the outline less well less cut) and real thickness
    ob = sc.objects["slab_S1"]
    zs = [v.co.z for v in ob.data.vertices]
    close(max(zs) - min(zs), 0.45 / 0.225, 1e-4)
    area_top = sum(f.area for f in ob.data.polygons if f.normal.z > 0.99) * 0.225**2
    outline = 50 * 20
    well = 10 * 8
    cut = P.polygon_area(P.slab_openings(p, "S1")[1][1]) if len(P.slab_openings(p, "S1")) > 1 else 0
    close(area_top, outline - well - abs(cut), 0.5)
    # the wall has a door: three solid pieces, the lintel's underside at the opening height
    w = sc.objects["walls_S0"]
    check(any(abs(v.co.z * 0.225 - 2.1) < 1e-4 for v in w.data.vertices), "lintel soffit at 2.1 m")
    # materials are per role and carry a tile size
    check(all("tile_size_units" in s.material for s in ob.material_slots))
    check(bpy.data.objects["troffers_r0"].visible_camera)


def test_world_uv_keeps_physical_scale():
    p, sc = _built()
    ob = sc.objects["slab_S0"]
    mat = ob.material_slots[0].material
    tile = float(mat["tile_size_units"])
    uv = ob.data.uv_layers["UVMap"].data
    top = [f for f in ob.data.polygons if f.normal.z > 0.99][0]
    pts = [(ob.data.vertices[ob.data.loops[i].vertex_index].co, uv[i].uv) for i in top.loop_indices]
    (c0, t0), (c1, t1) = pts[0], pts[1]
    d_units = (c1 - c0).length
    d_uv = math.hypot(t1[0] - t0[0], t1[1] - t0[1])
    close(d_uv * tile, d_units, 1e-3 * max(1.0, d_units))


def test_ceiling_has_troffer_cutouts_and_lights():
    import bpy

    from realism_kit.space import lighting

    p, sc = _built()
    n_before = len([o for o in bpy.data.objects if o.type == "LIGHT"])
    r = lighting.rig(sc, {"uplightShare": 0.0})
    check(r["count"] == sc.stats["troffers"] and n_before == 0, (r["count"], sc.stats["troffers"]))
    lens_obj = sc.objects["troffers_r0"]
    check(not lens_obj.visible_diffuse and lens_obj.visible_camera, "lens shows to the camera but does not light twice")
    ceil = sc.objects["ceiling_r0"]
    # every troffer is a hole in the ceiling: the ceiling's bottom face count is more than a plain polygon's
    check(len(ceil.data.polygons) > 2 * sc.stats["troffers"])
    t0 = sc.troffers[0]
    lights = [o for o in bpy.data.objects if o.type == "LIGHT"]
    lm = lights[0].data
    expected = 3000.0 / 683.0 / 0.225**2
    close(lm.energy, expected, 1e-3 * expected)


def test_lens_radiance_matches_area_light():
    """The emission the lens shows equals the radiance of the area light it stands for (P / pi A)."""
    import bmesh
    import bpy

    from realism_kit import geometry, render, units
    from realism_kit.space import lighting

    project(1.0)
    vals = []
    for mode in ("area", "emit"):
        geometry.new_scene()
        render.set_world_colour((0, 0, 0), 0.0)
        lighting.add_card((0, 0, 0), (0, 0, 1), size_m=1.0, albedo=0.5)
        lumens = 4.0 * 683.0
        if mode == "area":
            render.add_area_light("a", (0, 0, 2.0), (0, 0, 0), 4.0, 0.6, 6500, size_y_m=1.2)
        else:
            mesh = bpy.data.meshes.new("e")
            bm = bmesh.new()
            vs = [bm.verts.new(q) for q in ((-0.3, -0.6, 2), (-0.3, 0.6, 2), (0.3, 0.6, 2), (0.3, -0.6, 2))]
            bm.faces.new(vs)
            bm.to_mesh(mesh)
            o = bpy.data.objects.new("e", mesh)
            bpy.context.scene.collection.objects.link(o)
            m = bpy.data.materials.new("e")
            m.use_nodes = True
            nt = m.node_tree
            for n in list(nt.nodes):
                nt.nodes.remove(n)
            em = nt.nodes.new("ShaderNodeEmission")
            em.inputs["Strength"].default_value = lighting.lens_radiance(lumens, (0.6, 1.2))
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            nt.links.new(em.outputs[0], out.inputs[0])
            mesh.materials.append(m)
        cam = render.add_camera("c", (0, 0, 1.5), (0, 0, 0), 30)
        render.setup_cycles(samples=48, resolution=(48, 48), denoise=False, device="cpu", view_transform=("Standard",))
        d = tmpdir()
        bpy.context.scene.camera = cam
        bpy.context.scene.render.filepath = os.path.join(d, "x.png")
        a = render._render_array(os.path.join(d, "x.png"))
        vals.append(float(a[20:28, 20:28, :3].mean()))
    check(abs(vals[0] - vals[1]) < 0.02 * max(vals), vals)


def test_dead_troffers_are_dark():
    import bpy

    from realism_kit.space import build, lighting

    project(0.225)
    p = _plan()
    p["finishes"]["lens_off"] = {"kind": "plain", "albedo": [0.5, 0.5, 0.5], "roughness": 0.3}
    p["rooms"][0]["ceiling"]["troffers"]["deadShare"] = 0.5
    sc = build.build(p, tmpdir())
    dead = [t for t in sc.troffers if t["dead"]]
    check(0.3 < len(dead) / len(sc.troffers) < 0.7, len(dead) / len(sc.troffers))
    r = lighting.rig(sc, {"uplightShare": 0.0})
    check(r["count"] == len(sc.troffers) - len(dead), "dead fixtures carry no light")


def test_space_cli_validate():
    import json
    import subprocess
    import sys

    d = tmpdir()
    path = os.path.join(d, "plan.json")
    with open(path, "w") as fh:
        json.dump(_plan(), fh)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    r = subprocess.run([sys.executable, "-P", "-m", "realism_kit.cli", "space", "validate", path], cwd=root, capture_output=True, text=True,
                       env=dict(os.environ, PYTHONPATH=root))
    check('"ok": true' in r.stdout, r.stdout + r.stderr)


def _outward_ok(obj, centre):
    """Every face normal points away from ``centre`` (a point inside a convex solid)."""
    mw = obj.matrix_world
    bad = 0
    for f in obj.data.polygons:
        d = f.center - centre
        if d.dot(f.normal) <= 0:
            bad += 1
    return bad


def test_primitives_wind_outward():
    from mathutils import Vector

    from realism_kit.space import build

    project(0.225)
    p = _plan()
    sc = build.Scene(p, tmpdir())
    from realism_kit.space.mesh import Mesh

    m = Mesh("box", sc)
    m.box((1, 2, 3), (2, 1, 0.5), "paper", rot_deg=30)
    ob = sc.add(m)
    check(_outward_ok(ob, Vector((1, 2, 3)) * (1 / 0.225)) == 0, "box faces point inward")
    m = Mesh("beam", sc)
    m.beam((0, 0, 0), (4, 0, 2.3), 0.5, 0.2, "paper")
    ob = sc.add(m)
    check(_outward_ok(ob, Vector((2, 0, 1.15)) * (1 / 0.225)) == 0, "beam faces point inward")
    m = Mesh("cyl", sc)
    m.cyl((0, 0, 0), (0, 0, 2), 0.3, "paper", segments=16)
    ob = sc.add(m)
    check(_outward_ok(ob, Vector((0, 0, 1)) * (1 / 0.225)) == 0, "cylinder faces point inward")
    # a prism with a hole: top normals up, bottom down, hole walls toward the hole
    m = Mesh("prism", sc)
    m.prism([[0, 0], [4, 0], [4, 4], [0, 4]], 0, 1, holes=[[[1, 1], [3, 1], [3, 3], [1, 3]]], top="paper", bottom="paper", side="paper")
    ob = sc.add(m)
    ups = [f for f in ob.data.polygons if f.normal.z > 0.99]
    downs = [f for f in ob.data.polygons if f.normal.z < -0.99]
    close(sum(f.area for f in ups) * 0.225**2, 12.0, 1e-4)
    close(sum(f.area for f in downs) * 0.225**2, 12.0, 1e-4)
    hole_c = Vector((2, 2, 0.5)) * (1 / 0.225)
    for f in ob.data.polygons:
        if abs(f.normal.z) < 0.01:
            c = f.center
            inner = 0.9 < c.x * 0.225 < 3.1 and 0.9 < c.y * 0.225 < 3.1
            toward = (hole_c - c).dot(f.normal) > 0
            check(inner == toward, "side wall facing the wrong way")


def test_plan_schema_accepts_the_atrium_plan_and_stair_forms():
    import json

    from realism_kit import validate as V

    d = tmpdir()
    p = _plan()
    p["connectors"] = [
        _esc("a", "S0", "S3", "up", 0.0),
        {"id": "sp", "kind": "stair", "form": "spiral", "from": "S0", "to": "S3", "centre": [5, 5], "newelDiameter": 0.3, "radiusM": 1.4},
        {"id": "he", "kind": "stair", "form": "helical", "from": "S0", "to": "S2", "centre": [25, 0], "voidRadius": 2.5, "radiusM": 3.4},
    ]
    path = os.path.join(d, "plan.json")
    with open(path, "w") as fh:
        json.dump(p, fh)
    r = V.validate_file(path, "space-plan")
    check(r["ok"], "schema rejected a valid plan: %s" % r["errors"][:2])
    p["storeys"][0].pop("elevation")
    with open(path, "w") as fh:
        json.dump(p, fh)
    check(not V.validate_file(path, "space-plan")["ok"], "schema accepted a storey with no elevation")


def test_every_free_cut_edge_is_guarded():
    p = _plan()
    c = _esc("a", "S0", "S2", "up", 0)
    c["autoCut"] = True
    p["connectors"] = [c]
    cfg = P.cut_edge_config(p, c)
    check(cfg["parapet"]["type"] == "glass" and cfg["parapet"]["height"] >= 1.1, cfg)
    check(cfg["fasciaDepth"] > 0, "a cut edge has a fascia")
    check(P.validate(p)[0] == [], P.validate(p)[0])
    c["cutEdge"] = {"parapet": {"type": "none"}}
    check(any("no guard" in e for e in P.validate(p)[0]), "a plan that unguards a cut is an error")
    c["cutEdge"] = {"parapet": {"height": 0.9}}
    check(any("lower than" in e for e in P.validate(p)[0]), "a low guard is an error")
    # the edge across the top landing is the one without a guard
    c.pop("cutEdge")
    ov = P.cut_edge_overrides(p, c, "S2", P.connector_cut(p, c, "S2"))
    check(ov is not None and len(ov) == 1, ov)
    check(P.cut_edge_overrides(p, c, "S1", P.connector_cut(p, c, "S1")) is None, "a crossed storey is guarded all round")


def test_cut_guard_is_built_and_steps_are_cleated():
    p = _plan()
    c = _esc("a", "S0", "S2", "up", 0)
    c["autoCut"] = True
    p["connectors"] = [c]
    p["finishes"]["escalator_steps"] = {"kind": "plain", "albedo": [0.4, 0.4, 0.4], "roughness": 0.35, "metallic": 1.0}
    p["finishes"]["escalator_riser"] = {"kind": "plain", "albedo": [0.06, 0.06, 0.06], "roughness": 0.6}
    from realism_kit.space import build as B
    from realism_kit.space import connectors as CN

    project(0.225)

    sc = B.build(p, ".")
    check("parapet_S1" in sc.objects and len(sc.objects["parapet_S1"].data.polygons) > 0, "the S1 cut has a guard")
    ob = sc.objects["steps_a"]
    g = P.escalator_geometry(p, c)
    n_steps = round(g["rise"] / CN.RISER)
    # cleats: far more faces than a plain sawtooth (4 per step), ridges 8 mm apart
    check(len(ob.data.polygons) > 100 * n_steps, len(ob.data.polygons))
    zs = sorted({round(v.co.z * 0.225, 4) for v in ob.data.vertices})
    check(min(b - a for a, b in zip(zs, zs[1:]) if b - a > 1e-6) <= CN.CLEAT_DEPTH + 1e-4, "grooves are 6 mm deep")
    # the model seams: a one-storey unit has none, longer ones one more than the repeats
    check(P.model_seams(p, _esc("m", "S0", "S1", "up", 5)) == [])
    check(len(P.model_seams(p, c)) == 3, P.model_seams(p, c))


def test_demarcation_glass_edges_grade_and_specular():
    import bpy

    from realism_kit.space import build as B
    from realism_kit.space import connectors as CN

    project(0.225)
    p = _plan()
    c = _esc("a", "S0", "S1", "up", 0)
    p["connectors"] = [c]
    p["finishes"]["escalator_steps"] = {"kind": "plain", "albedo": [0.19, 0.19, 0.2], "roughness": 0.5}
    p["finishes"]["escalator_yellow"] = {"kind": "plain", "albedo": [0.6, 0.5, 0.1]}
    p["finishes"]["glass_edge"] = {"kind": "plain", "albedo": [0.45, 0.55, 0.5], "roughness": 0.1}
    p["finishes"]["paper"].update({"grade": [1.0, 1.1, 0.86], "specular": 0.1})
    sc = B.build(p, tmpdir())
    g = P.escalator_geometry(p, c)
    n_steps = round(g["rise"] / CN.RISER)
    ob = sc.objects["steps_a"]
    iy = [i for i, sl in enumerate(ob.material_slots) if sl.material.name == "escalator_yellow"][0]
    check(sum(1 for pl in ob.data.polygons if pl.material_index == iy) == 3 * n_steps, "40 mm yellow on both sides and the back edge of every tread")
    check(CN.DEMARC == 0.04, CN.DEMARC)
    # the cleat grooves share the tread finish (the tread reads light, not black)
    it = [i for i, sl in enumerate(ob.material_slots) if sl.material.name == "escalator_steps"][0]
    check(sum(1 for pl in ob.data.polygons if pl.material_index == it) > 60 * n_steps, "tread top profile is one finish")
    par = sc.objects["parapet_S1"]
    names = [sl.material.name for sl in par.material_slots]
    check("glass_edge" in names, names)
    ie = names.index("glass_edge")
    edge_faces = [pl for pl in par.data.polygons if pl.material_index == ie]
    check(len(edge_faces) >= 12, len(edge_faces))
    m = bpy.data.materials["paper"]
    check(abs(m["specular"] - 0.1) < 1e-9 and list(m["grade"]) == [1.0, 1.1, 0.86], (m.get("specular"), list(m.get("grade"))))
    mix = [n for n in m.node_tree.nodes if n.type == "MIX" and tuple(round(c_, 3) for c_ in n.inputs[7].default_value[:3]) == (1.0, 1.1, 0.86)]
    check(mix, "grade multiply node")


def test_cleats_run_front_to_back_and_albedo_warning():
    import bpy

    from realism_kit.space import build as B
    from realism_kit.space import connectors as CN

    project(0.225)
    p = _plan()
    c = _esc("a", "S0", "S1", "up", 0)
    p["connectors"] = [c]
    p["finishes"]["escalator_steps"] = {"kind": "plain", "albedo": [0.19, 0.19, 0.2]}
    sc = B.build(p, tmpdir())
    ob = sc.objects["steps_a"]
    it = [i for i, sl in enumerate(ob.material_slots) if sl.material.name == "escalator_steps"][0]
    g = P.escalator_geometry(p, c)
    tread = g["run"] / round(g["rise"] / CN.RISER)
    ext = []
    for pl in ob.data.polygons:
        if pl.material_index == it and abs(pl.normal.z) > 0.9:
            vs = [ob.data.vertices[i].co * 0.225 for i in pl.vertices]
            ext.append((max(v.x for v in vs) - min(v.x for v in vs), max(v.y for v in vs) - min(v.y for v in vs)))
    long_along = sum(1 for dx, dy in ext if dx > 0.9 * tread and dy < CN.CLEAT_PITCH)
    check(len(ext) > 0 and long_along > 0.9 * len(ext), "ridges and grooves run along the travel direction: %d of %d" % (long_along, len(ext)))
    p2 = _plan()
    p2["finishes"]["paper"]["albedo"] = [0.05, 0.05, 0.05]
    p2["finishes"]["ceil"]["grade"] = [1.5, 1.5, 1.5]
    err, warn = P.validate(p2)
    check(sum("outside 0.08-0.85" in w for w in warn) == 2, warn)
    err, warn = P.validate(_plan())
    check(not any("outside 0.08" in w for w in warn), warn)


def test_check_exposure_fails_on_clipped_walls():
    import json

    import bpy
    import numpy as np

    from realism_kit.space import run as R

    d = tmpdir()

    def png(name, left, right):
        im = bpy.data.images.new(name, 40, 20, alpha=False)
        a = np.ones((20, 40, 4), dtype=np.float32)
        a[:, :20, :3] = left
        a[:, 20:, :3] = right
        im.pixels.foreach_set(a.ravel())
        im.filepath_raw = os.path.join(d, name + ".png")
        im.file_format = "PNG"
        im.save()

    png("good", 0.72, 0.72)
    png("blown", 0.72, 1.0)
    json.dump({"images": [{"id": "good", "file": "good.png"}, {"id": "blown", "file": "blown.png"}, {"id": "other", "file": "good.png"}]},
              open(os.path.join(d, "render-index.json"), "w"))
    json.dump({"shots": [{"id": "good", "wallBox": [0, 0, 1, 1], "wallRange": [0.68, 0.77]}, {"id": "blown", "wallBox": [0, 0, 1, 1]}, {"id": "other"}]},
              open(os.path.join(d, "shots.json"), "w"))
    res = R.check_exposure(os.path.join(d, "render-index.json"), os.path.join(d, "shots.json"))
    check(res["failed"] == ["blown"] and not res["ok"] and res["unmetered"] == ["other"], res)
    good = [r for r in res["rows"] if r["id"] == "good"][0]
    check(abs(good["median"] - 0.72) < 0.02 and good["clipped"] == 0.0, good)
    res2 = R.check_exposure(os.path.join(d, "render-index.json"), os.path.join(d, "shots.json"), max_clip=0.6)
    check(res2["ok"], res2)


def test_render_index_has_scale_and_compare_reads_it():
    import json
    import math as _m

    from realism_kit import compare

    d = tmpdir()
    info = S.plan_shot(_plan(), {"id": "x", "kind": "eye", "storey": "S0", "at": [0, 0], "look": [10, 0, 1.6], "fovDeg": 60})
    check(abs(info["focusDistanceM"] - 10.0) < 1e-6, info["focusDistanceM"])
    mpp = 2 * info["focusDistanceM"] * _m.tan(_m.radians(60) / 2) / 1000
    path = os.path.join(d, "render-index.json")
    with open(path, "w") as fh:
        json.dump({"images": [{"id": "x", "metresPerPixelAtFocus": mpp}]}, fh)
    check(0.011 < mpp < 0.012, mpp)
    # advisory metrics stay out of the combined distance
    norm = {"lab_mean": 5.0, "edges": 1.0}
    check(abs(compare.combine(norm, ["lab_mean"]) - 1.0) < 1e-9, "advisory metric counted")
    check(compare.combine(norm) > 1.0)


def test_wear_marks_have_causes_and_allowed_colours():
    import numpy as np

    from realism_kit.space import build as B
    from realism_kit.space import wear as W

    for name, rgb in W.TINTS.items():
        check(W.tint_ok(rgb), "%s tint is neither yellow-brown nor grey: hue %s" % (name, W.hue_deg(rgb)))
    check(not W.tint_ok((0.1, 0.03, 0.02)), "a red-brown stain must be refused")
    a1 = W.shape_alpha("lane", np.random.RandomState(3))
    a2 = W.shape_alpha("lane", np.random.RandomState(3))
    check(np.array_equal(a1, a2) and 0.0 <= a1.min() and a1.max() <= 1.0, "textures are seeded")
    check(a1[:, 0].max() > a1[:, -1].max(), "a lane is strongest at the comb end")
    # scuff clusters: crisp streaks inside the stated size limits, nothing at the texture border
    check(W.SCUFF["thicknessM"][0] >= 0.005 and W.SCUFF["thicknessM"][1] <= 0.030, W.SCUFF)
    check(W.SCUFF["lengthM"][0] >= 0.05 and W.SCUFF["lengthM"][1] <= 0.40 and W.SCUFF["blurM"] <= 0.003, W.SCUFF)
    check(W.SCUFF["heightM"] == (0.05, 0.35) and 0.002 <= W.TIDE["widthM"][0] and W.TIDE["widthM"][1] <= 0.005, (W.SCUFF, W.TIDE))
    sa = W.shape_alpha("scuff", np.random.RandomState(4))
    check(sa.shape == (384, 2048) and sa[:8].max() == 0 and sa[-8:].max() == 0 and sa[:, :8].max() == 0 and sa[:, -8:].max() == 0, "scuff border empty")
    check(0.01 < sa.mean() < 0.25 and sa.max() > 0.5, "crisp streaks, not a haze: mean %.3f" % sa.mean())
    check(np.array_equal(sa, W.shape_alpha("scuff", np.random.RandomState(4))), "scuff texture is seeded")
    lane = W.shape_alpha("lane", np.random.RandomState(3), 512)
    plateau = lane[:, : int(512 * 1.5 / 3.5)]
    centre = plateau[int(512 * 0.5 - 512 * 0.35 / 1.3) : int(512 * 0.5 + 512 * 0.35 / 1.3)]
    check(centre.mean() > 0.7 and lane[:, -10:].max() < 0.05, "lane: strong for 1.5 m, gone at 3.5 m")
    edge = lane[: int(512 * 0.5 - 512 * 0.62 / 1.3)]
    check(edge.max() < 0.05, "lane is about 1.0 m wide")
    td = W.shape_alpha("tide1", np.random.RandomState(5))
    col = td[:, 2000]
    check(td[:, :6].max() == 0 and (td > 0.45).any() and 0.0 < (td > 0.45).sum(axis=0).mean() < 7.0, "tide line is a thin crisp line")
    check(W.fix_hue((0.07, 0.04, 0.01)) != (0.07, 0.04, 0.01) and W.tint_ok(W.fix_hue((0.07, 0.04, 0.01))), "a too-red tint is nudged to yellow-brown")
    project(0.225)
    p = _plan()
    c = _esc("a", "S0", "S2", "up", -6.0, x=-2.0)
    c["autoCut"] = True
    p["connectors"] = [c]
    p["finishes"]["escalator_steps"] = {"kind": "plain", "albedo": [0.4, 0.4, 0.4]}
    p["wear"] = {"seed": 2}
    sc = B.build(p, tmpdir())
    w = sc.info["wear"]
    check(w["marks"] > 4 and all(w["causes"]) and all(t["ok"] for t in w["tints"].values()), w)
    check(any("comb" in k for k in w["causes"]) and any("guard" in k for k in w["causes"]), list(w["causes"]))
    check(any(n.startswith("wear_") for n in sc.objects), "decal objects present")
    p2 = dict(p)
    p2.pop("wear")
    check("wear" not in B.build(p2, tmpdir()).info, "no wear block, no decals")
