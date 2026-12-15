"""Command line behind ``bin/rk``. Runs inside Blender (``blender -b --python cli.py -- <args>``).

    rk sample <builder> [--param k=v ...] [--wear k=v ...] [--palette '#hex,#hex'] [--tile-size-m M]
                        [--size-m 2.7] [--res 512] [--samples 64] [--no-corner] [--look NAME]
                        [--project FILE] [--level ID] --out DIR
    rk bake <builder> [--size 1024] [--maps color,normal,rough,metal] [--param k=v ...] [--stem S]
                        [--project FILE] [--level ID] --out DIR
    rk describe [builder]        builders, or one builder's params with defaults and ranges
    rk microsurface build RECIPE --out DIR [--res 1024] [--samples 48] [--set a.b=V]
    rk microsurface colorize DIR --palette P.json [--set k=v]   (re-colour in seconds)
    rk microsurface preview DIR --out OUT      swatch + sphere + eye-height tiled floor
    rk microsurface describe                   recipe and palette documentation
    rk macro build RECIPE --out DIR [--res 1024] [--seed N] [--tile DIR] [--set a.b=V]   tileable large-scale overlay
    rk macro preview DIR --tile TILE_DIR --out OUT [--transparency 0]   eye-height renders with / without
    rk macro describe
    rk printed build RECIPE --out DIR [--res 1024] [--stem S] [--seed N] [--set a.b=V]   wallpaper / ceiling-tile maps (numpy)
    rk printed colorize DIR --palette P.json [--set k=v]   colour from masks, structure untouched
    rk printed preview DIR --out OUT --kind wall|ceiling [--vent-dir DIR]   eye-height wall / ceiling renders
    rk printed tile DIR --out F.png [--n 2]   n x n tiled colour map
    rk printed describe
    rk compare --candidate IMG --ref IMG [--ref IMG ...] [--cand-crop x,y,w,h] [--ref-crop x,y,w,h]
               [--cand-mpp M] [--ref-mpp M] [--previous PREV.json] [--out ROUND.json]   metrics vs reference crops, gate
    rk check <which> --dir DIR   mesh | maps | lights | images | provenance | roundtrip | literals |
                                 schemas | all; writes DIR/checks.json, exit 1 on a failure
    rk space describe | validate PLAN | shots PLAN SHOTS | build PLAN --out F.blend | render PLAN SHOTS --out DIR   whole-space toolkit
    rk compile-recipe DIR        recipe -> registered builder scaffold or verification
    rk validate FILE [--schema]  (realism_kit/validate.py, no Blender)
    rk test                      (handled by bin/rk: runs tests/run.py)

``--level ID`` (same as ``REALISM_LEVEL``) picks that level's metres-per-unit from the project file's
``levels``; without it the element spec's ``level`` is used, else the project default.

Every command prints one ``RESULT <id> {json}`` line. Values of ``--param`` / ``--wear`` are parsed
as JSON when possible (``pile=1.2``, ``motif=chevron``).
"""

import argparse
import glob
import json
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from realism_kit import checks, contract  # noqa: E402


LEVEL_HELP = "level id whose metres-per-unit applies (default: the spec's level, else the project default)"


def _spec_level(el):
    """An element spec's ``level`` is the fallback when no --level / REALISM_LEVEL is given."""
    from realism_kit import units

    level = (el.spec or {}).get("level")
    if level:
        units.hint_level(level)


def _kv(items):
    out = {}
    for item in items or []:
        if "=" not in item:
            raise SystemExit("expected key=value, got %r" % item)
        key, val = item.split("=", 1)
        try:
            out[key] = json.loads(val)
        except json.JSONDecodeError:
            out[key] = val
    return out


def _parser():
    p = argparse.ArgumentParser(prog="rk", description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("builder")
        sp.add_argument("--param", action="append", default=[], metavar="K=V")
        sp.add_argument("--wear", action="append", default=[], metavar="K=V")
        sp.add_argument("--palette", default=None, help="comma-separated colours (hex or r g b)")
        sp.add_argument("--tile-size-m", type=float, default=None)
        sp.add_argument("--project", default=None, help="path to realism.project.json")
        sp.add_argument("--level", default=None, help=LEVEL_HELP)
        sp.add_argument("--out", required=True)

    s = sub.add_parser("sample")
    common(s)
    s.add_argument("--size-m", type=float, default=2.7)
    s.add_argument("--res", type=int, default=512)
    s.add_argument("--samples", type=int, default=64)
    s.add_argument("--no-corner", action="store_true")
    s.add_argument("--wall", default=None, metavar="BUILDER", help="neighbour surface on the corner sample's wall (default: neutral grey)")
    s.add_argument("--wall-param", action="append", default=[], metavar="K=V", help="parameters of the --wall builder")
    s.add_argument("--look", default=None)
    s.add_argument("--preview", action="store_true", help="also render the preview set (swatch + sphere, eye-height tiled floor)")
    s.add_argument("--distances-m", default=None, help="comma-separated, default 6.75,2.25,0.675")
    b = sub.add_parser("bake")
    common(b)
    b.add_argument("--size", type=int, default=1024)
    b.add_argument("--maps", default="color,normal,rough,metal")
    b.add_argument("--stem", default=None)
    b.add_argument("--samples", type=int, default=32)
    d = sub.add_parser("describe")
    d.add_argument("builder", nargs="?")

    ms = sub.add_parser(
        "microsurface",
        help="modelled micro-geometry patch -> structure maps; colour as a separate step",
        description="build: recipe.json -> high-poly tileable patch -> height/normal/ao/cavity/rough/mask/lum maps "
        "in --out (Blender, minutes). colorize: re-colour the maps with a palette JSON (seconds, structure "
        "maps untouched). describe: recipe and palette documentation. preview: the standard material "
        "preview set (swatch + sphere, eye-height tiled floor) of a map folder.",
    )
    mss = ms.add_subparsers(dest="ms_cmd", required=True)
    mb = mss.add_parser("build")
    mb.add_argument("recipe")
    mb.add_argument("--out", required=True)
    mb.add_argument("--res", type=int, default=1024)
    mb.add_argument("--samples", type=int, default=48)
    mb.add_argument("--stem", default=None)
    mb.add_argument("--seed", type=int, default=None)
    mb.add_argument("--set", action="append", default=[], metavar="a.b=V", help="override a recipe value (dotted path, JSON value)")
    mb.add_argument("--project", default=None)
    mb.add_argument("--level", default=None, help=LEVEL_HELP)
    mc = mss.add_parser("colorize")
    mc.add_argument("dir")
    mc.add_argument("--palette", required=True, help="palette JSON file")
    mc.add_argument("--set", action="append", default=[], metavar="K=V", help="override a palette value")
    mc.add_argument("--stem", default=None)
    mss.add_parser("describe")
    mp = mss.add_parser("preview")
    mp.add_argument("dir", help="map folder (structure maps + colour)")
    mp.add_argument("--out", required=True)
    mp.add_argument("--tile-size-m", type=float, default=None)
    mp.add_argument("--res", type=int, default=1024)
    mp.add_argument("--samples", type=int, default=64)
    mp.add_argument("--project", default=None)
    mp.add_argument("--level", default=None, help=LEVEL_HELP)
    mp.add_argument("--name", default=None)
    mp.add_argument("--sheen", type=float, default=0.0)
    mp.add_argument("--agx", action="store_true", help="AgX view transform (look render); default Standard (colour check)")

    mc_ = sub.add_parser(
        "macro",
        help="large-scale tileable overlay maps (blotches, pile-crush patches, broadloom seams)",
        description="build: recipe.json -> seamless overlay maps at a stated physical size W (numpy only, seconds). "
        "preview: eye-height renders of a tile with and without the overlay. describe: recipe documentation.",
    )
    mcs = mc_.add_subparsers(dest="mc_cmd", required=True)
    cb = mcs.add_parser("build")
    cb.add_argument("recipe")
    cb.add_argument("--out", required=True)
    cb.add_argument("--res", type=int, default=None, help="pixels per side (recipe default 1024)")
    cb.add_argument("--seed", type=int, default=None)
    cb.add_argument("--stem", default=None)
    cb.add_argument("--tile", default=None, metavar="DIR", help="microsurface map folder: its mean colour sets the hue of the lightening pixels")
    cb.add_argument("--set", action="append", default=[], metavar="a.b=V", help="override a recipe value (dotted path, JSON value)")
    mcs.add_parser("describe")
    cp = mcs.add_parser("preview")
    cp.add_argument("dir", help="macro map folder (from build)")
    cp.add_argument("--tile", required=True, metavar="DIR", help="microsurface map folder of the tile")
    cp.add_argument("--out", required=True)
    cp.add_argument("--transparency", type=float, default=0.0)
    cp.add_argument("--sheen", type=float, default=0.5)
    cp.add_argument("--res", type=int, default=1024)
    cp.add_argument("--samples", type=int, default=64)
    cp.add_argument("--distances-m", default="1,3,10")
    cp.add_argument("--project", default=None)
    cp.add_argument("--level", default=None, help=LEVEL_HELP)

    cm = sub.add_parser(
        "compare",
        help="machine metrics of a candidate crop against reference crops, with a pass/fail gate between rounds",
        description="Crops, matches scale (metres per pixel) and exposure, then reports Lab colour, spectrum, texture, "
        "repetition, edge and flatness distances (numpy only, no models). With --previous the round passes only if the "
        "combined distance fell and no metric regressed beyond the tolerance. Run before the vision critic.",
    )
    cm.add_argument("--candidate", required=True)
    cm.add_argument("--cand-crop", default=None, metavar="x,y,w,h", help="pixels from the top-left")
    cm.add_argument("--cand-mpp", type=float, default=None, help="metres per pixel of the candidate crop's source image")
    cm.add_argument("--cand-index", default=None, metavar="render-index.json", help="a space render index: with --shot, takes metresPerPixelAtFocus as --cand-mpp")
    cm.add_argument("--shot", default=None, help="the shot id in --cand-index (default: the candidate file's stem)")
    cm.add_argument("--advisory", action="append", default=[], metavar="METRIC", help="tag a metric advisory (repeat or comma list): shown, but not in the combined distance or the gate (e.g. lab_mean when the references are white and the target is yellow)")
    cm.add_argument("--repeats", type=int, default=1, metavar="N", help="noise estimate: repeat the comparison on N jittered crops (90 percent area) and report each metric's std; warns when the gate tolerance is under twice the noise")
    cm.add_argument("--ref", action="append", default=[], required=True, help="reference image (repeat); PNG, or any format through Blender")
    cm.add_argument("--ref-crop", action="append", default=[], metavar="x,y,w,h", help="once, or once per --ref")
    cm.add_argument("--ref-mpp", action="append", default=[], help="metres per pixel; once, or once per --ref")
    cm.add_argument("--previous", default=None, help="an earlier compare JSON: per-metric movement and the gate")
    cm.add_argument("--out", default=None, help="write the compare JSON here")
    cm.add_argument("--size", type=int, default=512, help="largest working square, px (default 512)")

    pr = sub.add_parser(
        "printed",
        help="printed / moulded tileable surfaces (wallpaper, ceiling tile): structure maps, then colour",
        description="build: recipe.json -> height/normal/rough/metal + mask maps (numpy, seconds). colorize: palette -> "
        "colour map, structure untouched. preview: wall at 1 and 3 m or ceiling looking up, calibrated rig. "
        "tile: n x n tiled colour map. describe: recipe and palette documentation.",
    )
    prs = pr.add_subparsers(dest="pr_cmd", required=True)
    pb = prs.add_parser("build")
    pb.add_argument("recipe")
    pb.add_argument("--out", required=True)
    pb.add_argument("--res", type=int, default=None)
    pb.add_argument("--stem", default=None)
    pb.add_argument("--seed", type=int, default=None)
    pb.add_argument("--set", action="append", default=[], metavar="a.b=V")
    pb.add_argument("--project", default=None)
    pb.add_argument("--level", default=None, help=LEVEL_HELP)
    pc = prs.add_parser("colorize")
    pc.add_argument("dir")
    pc.add_argument("--palette", required=True)
    pc.add_argument("--set", action="append", default=[], metavar="K=V")
    pc.add_argument("--stem", default=None)
    prs.add_parser("describe")
    pt = prs.add_parser("tile")
    pt.add_argument("dir")
    pt.add_argument("--out", required=True)
    pt.add_argument("--n", type=int, default=2)
    pv = prs.add_parser("preview")
    pv.add_argument("dir")
    pv.add_argument("--out", required=True)
    pv.add_argument("--kind", choices=["wall", "ceiling"], required=True)
    pv.add_argument("--vent-dir", default=None, help="ceiling: map folder of a vent tile to lay in the grid")
    pv.add_argument("--name", default=None)
    pv.add_argument("--res", type=int, default=1024)
    pv.add_argument("--samples", type=int, default=64)
    pv.add_argument("--agx", action="store_true", help="AgX view transform (look render) instead of Standard")
    pv.add_argument("--power-w", type=float, default=None, help="skip the calibration and use this light power")
    pv.add_argument("--project", default=None)
    pv.add_argument("--level", default=None, help=LEVEL_HELP)

    sp = sub.add_parser("space", help="architectural spaces: plan, build, shots, render")
    sps = sp.add_subparsers(dest="sp_cmd", required=True)
    sps.add_parser("describe")
    spv = sps.add_parser("validate")
    spv.add_argument("plan")
    spv.add_argument("--files", action="store_true", help="also check that map folders exist")
    sph = sps.add_parser("shots")
    sph.add_argument("plan")
    sph.add_argument("shots")
    sph.add_argument("--out", default=None)
    spb = sps.add_parser("build")
    spb.add_argument("plan")
    spb.add_argument("--out", required=True, help="a .blend to write")
    spb.add_argument("--no-lights", action="store_true")
    spb.add_argument("--project", default=None)
    spb.add_argument("--level", default=None, help=LEVEL_HELP)
    spr = sps.add_parser("render")
    spr.add_argument("plan")
    spr.add_argument("shots")
    spr.add_argument("--out", required=True)
    spr.add_argument("--only", default=None, help="comma-separated shot ids")
    spr.add_argument("--samples", type=int, default=128)
    spr.add_argument("--width", type=int, default=1600)
    spr.add_argument("--device", default="auto")
    spr.add_argument("--seed", type=int, default=7)
    spr.add_argument("--ev", type=float, default=None, help="fixed exposure (skips the grey-card probe)")
    spr.add_argument("--standard", action="store_true", help="Standard view transform instead of AgX")
    spr.add_argument("--view-transform", default=None, help="Blender view transform name, e.g. 'Khronos PBR Neutral' (overrides --standard)")
    spr.add_argument("--save-blend", default=None)
    spr.add_argument("--lighting", default=None)
    spr.add_argument("--project", default=None)
    spr.add_argument("--level", default=None, help=LEVEL_HELP)

    spe = sps.add_parser("check-exposure", help="frontal-wall median and clipped share per shot of a render index")
    spe.add_argument("index")
    spe.add_argument("--shots", required=True)
    spe.add_argument("--max-clip", type=float, default=0.02)
    spe.add_argument("--project", default=None)
    spe.add_argument("--level", default=None, help=LEVEL_HELP)

    k = sub.add_parser(
        "check",
        help="machine gates of the stage files",
        description="Run a machine gate on an element directory and write DIR/checks.json. "
        "Exit status 1 when a check fails (warnings do not fail unless --strict).",
    )
    k.add_argument("which", choices=list(checks.CHECKS) + ["all"])
    k.add_argument("--dir", required=True, help="element directory (projects/<name>/elements/<id>)")
    k.add_argument("--project", default=None, help="path to realism.project.json")
    k.add_argument("--level", default=None, help=LEVEL_HELP)
    k.add_argument("--engine", default=None, help="engine profile name or path (default: the project's)")
    k.add_argument("--no-write", action="store_true", help="do not touch checks.json")
    k.add_argument("--strict", action="store_true", help="warnings fail too")
    k.add_argument("--tolerance", type=float, default=checks.DIM_TOLERANCE, help="relative size tolerance (default 0.02)")
    k.add_argument("--expect", action="append", default=[], metavar="AXIS=M", help="size override, axis x|y|z|smallest|largest")
    k.add_argument("--blend", default=None, help="mesh/lights: a .blend to check instead of running build_*.py")
    k.add_argument("--script", default=None, help="mesh/lights/roundtrip: the build script (default: first build_*.py)")
    k.add_argument("--allow-open", action="append", default=[], metavar="OBJECT", help="mesh: object allowed boundary edges")
    k.add_argument("--allow-floating", action="store_true", help="mesh: separate parts are intended")
    k.add_argument("--maps-dir", default=None, help="maps: folder of PNGs (default DIR/work/bake)")
    k.add_argument("--stem", default=None, help="maps: file stem (default the spec's element id)")
    k.add_argument("--height", default=None, help="maps: height PNG, to verify the normal convention")
    k.add_argument("--size", type=int, default=None, help="maps: expected texture size in px")
    k.add_argument("--tile-m", type=float, default=None, help="maps: tile size in metres, for texel density")
    k.add_argument("--min-density", type=float, default=None, help="maps: minimum px per metre")
    k.add_argument("--tiling", choices=["yes", "no"], default=None, help="maps: force or skip the seam test")
    k.add_argument("--seam-axes", choices=["xy", "y"], default="xy", help="maps: y = gate only the top/bottom wrap (a designed seam sits on the left/right edge, reported as a warning)")
    k.add_argument("--images-dir", default=None, help="images: check every PNG in this folder")
    k.add_argument("--min-width", type=int, default=checks.MIN_IMAGE_WIDTH, help="images: smallest width (default 200)")
    k.add_argument("--fbx", default=None, help="roundtrip: FBX to re-import (default work/export/*.fbx, else export the build script)")
    k.add_argument("--files", nargs="*", default=None, help="literals: scripts to scan (default DIR/build_*.py)")

    v = sub.add_parser(
        "views",
        help="standard review renders of an element, with an index",
        description="Render the standard views into DIR/work/renders/ and write index.json (settings "
        "hash included). Object target: front, back, left, right, top, two three-quarter views and a "
        "close-up (first --count of them). Material target: the element sample (flat and corner at "
        "three distances).",
    )
    v.add_argument("--dir", required=True, help="element directory")
    v.add_argument("--target", required=True, choices=["material", "object"])
    v.add_argument("--count", type=int, default=8, help="object: how many of the 8 views (default 8)")
    v.add_argument("--project", default=None, help="path to realism.project.json")
    v.add_argument("--level", default=None, help=LEVEL_HELP)
    v.add_argument("--res", type=int, default=512)
    v.add_argument("--samples", type=int, default=64)
    v.add_argument("--blend", default=None, help="object: a .blend instead of running build_<element>.py")
    v.add_argument("--script", default=None, help="object: the build script (default first build_*.py)")
    v.add_argument("--front", default=None, choices=["+Y", "-Y", "+X", "-X"], help="object: the side it faces (default: the engine profile's, else +Y)")
    v.add_argument("--engine", default=None, help="engine profile name or path, for the front axis")
    v.add_argument("--closeup-at", default=None, metavar="X,Y,Z", help="object: close-up target in metres (default: middle of the front/ground line)")
    v.add_argument("--closeup-m", type=float, default=0.5, help="object: close-up distance in metres")
    v.add_argument("--fov", type=float, default=40.0)
    v.add_argument("--builder", default=None, help="material: builder (default: the recipe's)")
    v.add_argument("--param", action="append", default=[], metavar="K=V")
    v.add_argument("--wear", action="append", default=[], metavar="K=V")
    v.add_argument("--palette", default=None)
    v.add_argument("--tile-size-m", type=float, default=None)
    v.add_argument("--wall", default=None, metavar="BUILDER", help="material: neighbour wall builder (default neutral grey)")
    v.add_argument("--wall-param", action="append", default=[], metavar="K=V")
    v.add_argument("--maps", default=None, metavar="DIR", help="material: use a microsurface map folder instead of a builder")
    v.add_argument("--preview", action="store_true", help="material: also render the preview set (swatch + sphere, eye-height tiled floor)")
    v.add_argument("--preview-res", type=int, default=1024)
    v.add_argument("--sheen", type=float, default=0.0, help="material from --maps: Principled sheen weight (default 0)")
    v.add_argument("--agx", action="store_true", help="material: AgX view transform for the preview set (look render; default Standard)")
    v.add_argument("--standard", action="store_true", help="material: Standard view transform (no AgX tone curve) for the flat/corner sample")
    v.add_argument("--key-power-w", type=float, default=None, help="material: key power of the flat/corner sample (default 30)")
    v.add_argument("--subdir", default=None, help="write to work/renders/<subdir>/ (own index.json) instead of work/renders/")

    r = sub.add_parser(
        "compile-recipe",
        help="recipe -> registered builder scaffold (or verification)",
        description="Validate recipe.md / recipe.json of an element directory. If its builder is "
        "already registered, verify the parameter ranges against describe(); otherwise write a "
        "scaffold projects/<project>/materials/<builder>.py that registers the builder (layer "
        "functions still to be filled in by the agent). Exit 1 on any failure.",
    )
    r.add_argument("dir", help="element directory (or a recipe file)")
    r.add_argument("--project-name", default=None, help="project folder under projects/ (default: from the path)")
    r.add_argument("--projects-dir", default=None, help="projects root (default: the kit's projects/)")
    r.add_argument("--force", action="store_true", help="overwrite an existing module")
    return p


def _spec(args):
    return {
        "builder": args.builder,
        "params": _kv(args.param),
        "wear": _kv(args.wear),
        "palette": [c.strip() for c in args.palette.split(",")] if args.palette else None,
        "tile_size_m": args.tile_size_m,
    }


def cmd_sample(args):
    from realism_kit import sample

    kwargs = {}
    if args.distances_m:
        kwargs["distances_m"] = tuple(float(x) for x in args.distances_m.split(","))
    spec = _spec(args)
    if args.wall:
        kwargs["wall"] = {"builder": args.wall, "params": _kv(args.wall_param)}
    elif args.wall_param:
        raise SystemExit("--wall-param needs --wall BUILDER")
    manifest = sample.sample(
        spec,
        args.out,
        size_m=args.size_m,
        resolution=(args.res, args.res),
        samples=args.samples,
        corner=not args.no_corner,
        look=args.look,
        **kwargs,
    )
    files = [os.path.join(manifest["out_dir"], f["path"]) for f in manifest["files"]]
    if args.preview:
        pm = sample.preview(spec, args.out)
        files += [os.path.join(pm["out_dir"], f["path"]) for f in pm["files"]]
    return {"manifest": os.path.join(manifest["out_dir"], "manifest.json"), "files": files}


def cmd_bake(args):
    from realism_kit import bake, materials

    spec = _spec(args)
    mat = materials.build(
        spec["builder"], spec["builder"], spec["params"], spec["palette"], spec["wear"], spec["tile_size_m"]
    )
    stem = args.stem or materials.resolve(args.builder)
    maps = tuple(m.strip() for m in args.maps.split(",") if m.strip())
    paths = bake.bake(mat, os.path.abspath(args.out), stem, size=args.size, maps=maps, samples=args.samples)
    out = {"maps": paths, "size": args.size}
    if "color" in paths and mat.get("tile_size_units") is not None:
        out["seam_error_color"] = round(bake.seam_error(paths["color"]), 5)
    return out


def cmd_views(args):
    from realism_kit import checks_scene as cs
    from realism_kit import recipe, sample, validate, views

    el = checks.Element(args.dir)
    _spec_level(el)
    renders = os.path.join(el.work, "renders", *([args.subdir] if args.subdir else []))
    if args.target == "object":
        objs, source = cs.load_objects(el, args.blend, args.script)
        if not objs:
            raise ValueError("no mesh objects: %s has no build_*.py and no --blend was given" % el.dir)
        front = args.front or views.front_from_profile(checks.engine_profile(args.engine))
        at = [float(v) for v in args.closeup_at.split(",")] if args.closeup_at else None
        if at is not None and len(at) != 3:
            raise ValueError("--closeup-at wants X,Y,Z in metres")
        shots, settings = views.render_object_views(
            objs, os.path.join(renders, "views"), count=args.count, front=front, fov_deg=args.fov,
            closeup_m=args.closeup_m, closeup_at_m=at, resolution=(args.res, args.res), samples=args.samples,
        )
        for s in shots:
            s["file"] = "views/" + s["file"]
        settings["source"] = os.path.relpath(source, el.dir) if os.path.isabs(source) else source
        doc = views.write_index(renders, el.id, "object", shots, settings)
    else:
        wall = {"builder": args.wall, "params": _kv(args.wall_param)} if args.wall else None
        if args.maps:
            from realism_kit import geometry, microsurface

            geometry.new_scene()
            subject = microsurface.material_from_maps(os.path.abspath(args.maps), name=el.id, tile_size_m=args.tile_size_m, sheen=args.sheen)
            builder = "microsurface"
        else:
            builder = args.builder
            if not builder:
                builder = validate.read_instance(recipe.find_recipe(el.dir))["builder"]
            subject = {"builder": builder, "params": _kv(args.param), "wear": _kv(args.wear),
                       "palette": [c.strip() for c in args.palette.split(",")] if args.palette else None,
                       "tile_size_m": args.tile_size_m}
        man = sample.sample(subject, os.path.join(renders, "sample"), resolution=(args.res, args.res),
                            samples=args.samples, wall=wall, fov_deg=args.fov, name=el.id if args.maps else None,
                            view_transform=("Standard",) if args.standard else None,
                            **({"key_power_w": args.key_power_w} if args.key_power_w else {}))
        shots = []
        for n, f in enumerate(man["files"], start=1):
            shots.append({
                "id": "S%02d_%s_%s" % (n, f["view"], sample._slug(f["distance_m"])), "kind": "render", "view": f["view"],
                "file": "sample/" + f["path"], "camera_position_m": f["camera_position_m"],
                "distance_m": f["distance_m"], "fov_deg": args.fov, "seed": man["render"].get("seed", 0),
                "view_transform": man["render"].get("view_transform"),
                **({"junction_uv": f["junction_uv"]} if "junction_uv" in f else {}),
            })
        settings = {"render": man["render"], "light": man["light"], "subject": man["subject"],
                    "wall": man.get("wall"), "distances_m": man["distances_m"]}
        if args.preview:
            pv_subject = subject if args.maps else subject
            pm = sample.preview(pv_subject, os.path.join(renders, "preview"), name=el.id,
                                resolution=(args.preview_res, int(args.preview_res * 2 / 3)), samples=args.samples,
                                **({"key_power_w": args.key_power_w} if args.key_power_w else {}),
                                **({"view_transform": ("AgX",)} if args.agx else {}))
            for n, f in enumerate(pm["files"], start=1):
                shots.append({
                    "id": "P%02d_%s%s" % (n, f["view"], ("_" + sample._slug(f["distance_m"])) if "distance_m" in f else ""),
                    "kind": "render", "view": "preview_" + f["view"], "file": "preview/" + f["path"],
                    "camera_position_m": f["camera_position_m"], "distance_m": f.get("distance_m"),
                    "fov_deg": sample.EYE_FOV_DEG if f["view"] == "eye" else 40.0, "seed": 0,
                    "view_transform": pm["render"].get("view_transform"),
                })
            settings["preview"] = {k: pm[k] for k in ("render", "swatch_rig", "eye", "tile_size_m")}
        doc = views.write_index(renders, el.id, "material", shots, settings)
    return {"index": os.path.join(renders, "index.json"), "target": args.target, "count": len(shots),
            "settingsHash": doc["settingsHash"], "files": [os.path.join(renders, s["file"]) for s in shots]}


def _dotted(items):
    out = {}
    for item in items or []:
        key, val = item.split("=", 1)
        try:
            val = json.loads(val)
        except json.JSONDecodeError:
            pass
        cur = out
        parts = key.split(".")
        for part in parts[:-1]:
            cur = cur.setdefault(part, {})
        cur[parts[-1]] = val
    return out


def cmd_microsurface(args):
    from realism_kit import microsurface as ms

    if args.ms_cmd == "describe":
        return ms.describe()
    if args.ms_cmd == "build":
        man = ms.build(args.recipe, args.out, res=args.res, samples=args.samples, stem=args.stem, seed=args.seed, overrides=_dotted(args.set))
        return {"out": os.path.abspath(args.out), "manifest": os.path.join(os.path.abspath(args.out), "manifest.json"),
                "maps": man["maps"], "patchSizeM": man["patchSizeM"], "texelM": man["texelM"], "pixelsPerRowPitch": man["pixelsPerRowPitch"],
                "triangles": man["geometry"]["triangles"]}
    if args.ms_cmd == "colorize":
        rec = ms.colorize(args.dir, args.palette, overrides=_kv(args.set), stem=args.stem)
        return {"color": os.path.join(args.dir, rec["file"]), "sha256": rec["sha256"], "meanLinear": rec["meanLinear"], "meanLuminance": rec["meanLuminance"]}
    if args.ms_cmd == "preview":
        from realism_kit import geometry, sample

        geometry.new_scene()
        mat = ms.material_from_maps(os.path.abspath(args.dir), name=args.name or "microsurface", tile_size_m=args.tile_size_m, sheen=args.sheen)
        man = sample.preview(mat, os.path.abspath(args.out), name=args.name or ms.load_manifest(args.dir)["stem"],
                             resolution=(args.res, int(args.res * 2 / 3)), samples=args.samples,
                             **({"view_transform": ("AgX",)} if args.agx else {}))
        return {"files": [os.path.join(man["out_dir"], f["path"]) for f in man["files"]], "manifest": os.path.join(man["out_dir"], "preview.json")}
    raise SystemExit("unknown microsurface command")


def cmd_compare(args):
    from realism_kit import compare

    cand_mpp = args.cand_mpp
    if args.cand_index and cand_mpp is None:
        with open(args.cand_index) as fh:
            idx = json.load(fh)
        sid = args.shot or os.path.splitext(os.path.basename(args.candidate))[0]
        hit = next((i for i in idx.get("images", []) if i["id"] == sid), None)
        if hit is None or "metresPerPixelAtFocus" not in hit:
            raise SystemExit("rk compare: no metresPerPixelAtFocus for shot %r in %s" % (sid, args.cand_index))
        cand_mpp = hit["metresPerPixelAtFocus"]
    advisory = [m for a in args.advisory for m in a.split(",") if m]
    doc = compare.run(args.candidate, args.ref, cand_crop=args.cand_crop, cand_mpp=cand_mpp, advisory=advisory, repeats=args.repeats, ref_crops=args.ref_crop,
                      ref_mpps=args.ref_mpp, previous=args.previous, out=args.out, size=args.size)
    print(compare.summary(doc))
    gate = doc["gate"]["status"]
    return {"ok": gate != "fail", "combined": doc["combined"], "gate": gate, "norm": {k: v["norm"] for k, v in doc["metrics"].items()},
            "out": os.path.abspath(args.out) if args.out else None}


def cmd_macro(args):
    from realism_kit import macro

    if args.mc_cmd == "describe":
        return macro.describe()
    if args.mc_cmd == "build":
        man = macro.build(args.recipe, args.out, res=args.res, seed=args.seed, stem=args.stem, overrides=_dotted(args.set), tile_dir=args.tile)
        return {"out": os.path.abspath(args.out), "manifest": os.path.join(os.path.abspath(args.out), "manifest.json"), "sizeM": man["sizeM"],
                "res": man["res"], "texelM": man["texelM"], "files": man["files"], "stats": man["stats"]["total"], "usage": man["usage"]}
    if args.mc_cmd == "preview":
        dists = tuple(float(x) for x in args.distances_m.split(","))
        out = macro.preview(args.tile, args.dir, args.out, transparency=args.transparency, sheen=args.sheen, distances_m=dists,
                            resolution=(args.res, int(args.res * 2 / 3)), samples=args.samples)
        return {"files": [os.path.join(os.path.abspath(args.out), f["path"]) for f in out["files"]], "manifest": os.path.join(os.path.abspath(args.out), "preview.json")}
    raise SystemExit("unknown macro command")


def cmd_printed(args):
    from realism_kit import printed

    if args.pr_cmd == "describe":
        return printed.describe()
    if args.pr_cmd == "build":
        man = printed.build(args.recipe, args.out, res=args.res, stem=args.stem, seed=args.seed, overrides=_dotted(args.set))
        return {"out": os.path.abspath(args.out), "manifest": os.path.join(os.path.abspath(args.out), "manifest.json"), "res": man["res"],
                "patchSizeM": man["patchSizeM"], "pixelsPerMetre": man["pixelsPerMetre"], "maps": man["maps"], "stats": man["stats"]}
    if args.pr_cmd == "colorize":
        rec = printed.colorize(args.dir, args.palette, overrides=_kv(args.set), stem=args.stem)
        return {"color": os.path.join(args.dir, rec["file"]), "sha256": rec["sha256"], "meanLinear": rec["meanLinear"], "meanLuminance": rec["meanLuminance"]}
    if args.pr_cmd == "tile":
        return {"file": printed.tile_colour_preview(args.dir, args.out, args.n)}
    if args.pr_cmd == "preview":
        from realism_kit import printed_preview as pp

        vt = ("AgX",) if args.agx else ("Standard",)
        common = dict(name=args.name, resolution=(args.res, int(args.res * 2 / 3)), samples=args.samples, view_transform=vt, power_w=args.power_w)
        if args.kind == "wall":
            man = pp.preview_wall(os.path.abspath(args.dir), os.path.abspath(args.out), **common)
        else:
            man = pp.preview_ceiling(os.path.abspath(args.dir), os.path.abspath(args.out), vent_maps=args.vent_dir and os.path.abspath(args.vent_dir), **common)
        return {"files": [os.path.join(man["out_dir"], f["path"]) for f in man["files"]], "rig": man["rig"]}
    raise SystemExit("unknown printed command")


def cmd_space(args):
    from realism_kit.space import plan as SP

    if args.sp_cmd == "describe":
        return SP.describe()
    if args.sp_cmd == "check-exposure":
        from realism_kit.space import run as _run

        res = _run.check_exposure(args.index, args.shots, args.max_clip)
        for r in res["rows"]:
            print("%-14s median %.3f  clipped %4.1f%%  %s" % (r["id"], r["median"], 100 * r["clipped"], "FAIL " + "; ".join(r["fail"]) if r["fail"] else "ok"))
        if res["unmetered"]:
            print("no wallBox (not metered): " + ", ".join(res["unmetered"]))
        if not res["ok"]:
            print("check-exposure FAILED: " + ", ".join(res["failed"]))
        return res
    plan_path = os.path.abspath(args.plan)
    if args.sp_cmd == "validate":
        plan = SP.load(plan_path)
        errs, warns = SP.validate(plan, base_dir=os.path.dirname(plan_path), check_files=args.files)
        return {"ok": not errs, "errors": errs, "warnings": warns, "storeys": len(plan.get("storeys", [])),
                "connectors": len(plan.get("connectors", []))}
    if args.sp_cmd == "shots":
        from realism_kit.space import shots as SS

        plan = SP.load(plan_path)
        with open(args.shots) as fh:
            doc = json.load(fh)
        infos = SS.plan_all(plan, doc)
        if args.out:
            with open(args.out, "w") as fh:
                json.dump({"shots": infos}, fh, indent=2)
        return {"ok": True, "shots": infos}
    from realism_kit.space import run

    if args.sp_cmd == "build":
        import bpy

        plan, sc, rig = run.build_scene(plan_path, with_lights=not args.no_lights)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.out))
        return {"ok": True, "blend": os.path.abspath(args.out), "stats": sc.stats, "lights": rig and rig["count"], "info": sc.info.get("models")}
    if args.sp_cmd == "render":
        idx, sc, path = run.render_shots(plan_path, os.path.abspath(args.shots), args.out, only=args.only.split(",") if args.only else None,
                                         samples=args.samples, width=args.width, device=args.device, seed=args.seed,
                                         view_transform=(args.view_transform,) if args.view_transform else (("Standard",) if args.standard else ("AgX", "Standard")),
                                         lighting_path=args.lighting, exposure_ev=args.ev, save_blend=args.save_blend)
        return {"ok": True, "index": path, "exposure": idx["exposure"], "images": [{k: i[k] for k in ("id", "file", "stats")} for i in idx["images"]]}
    raise SystemExit("unknown space command")


def cmd_compile_recipe(args):
    from realism_kit import recipe

    res = recipe.compile_recipe(args.dir, args.project_name, args.projects_dir, args.force)
    for subject, status, message in res["rows"]:
        if status != "pass":
            print("%-5s %s: %s" % (status, subject, message))
    res["rows"] = [{"subject": a, "status": b, "message": c} for a, b, c in res["rows"]]
    return res


def cmd_describe(args):
    from realism_kit import materials

    if args.builder:
        return materials.describe(args.builder)
    return {"builders": {n: materials.describe(n)["doc"] for n in materials.builders()}}


def _display_path(path):
    """Path relative to the kit when inside it (so committed checks.json is machine independent)."""
    rel = os.path.relpath(path, _ROOT)
    return path if rel.startswith("..") else rel


def _blender_check(name, el, args, state):
    """One scene check of ``rk check`` (needs Blender); ``state`` caches the loaded objects."""
    from realism_kit import checks_scene as cs

    spec = el.spec
    profile = checks.engine_profile(args.engine)

    def objects():
        if "objs" not in state:
            state["objs"] = cs.load_objects(el, args.blend, args.script)
        return state["objs"]

    if name == "mesh":
        objs, source = objects()
        if not objs:
            return checks.skipped("mesh", source)
        res = cs.check_mesh(
            objs, spec, profile, args.tolerance, checks.parse_expect(args.expect),
            allow_open=args.allow_open, allow_floating=args.allow_floating,
        )
        res.items.insert(0, {"name": "source", "status": checks.PASS, "message": os.path.relpath(source, el.dir) if os.path.isabs(source) else source})
        return res
    if name == "maps":
        mdir = args.maps_dir or os.path.join(el.work, "bake")
        if not os.path.isdir(mdir):
            return checks.skipped("maps", "no map folder %s" % mdir)
        tiling = None if args.tiling is None else args.tiling == "yes"
        return cs.check_maps(
            mdir, spec, profile, stem=args.stem, size=args.size, tiling=tiling, height=args.height,
            min_density=args.min_density, tile_m=args.tile_m, seam_axes=args.seam_axes,
        )
    if name == "lights":
        sources, notes = [], []
        lj = el.path("lighting.json")
        if os.path.isfile(lj):
            sources, notes = cs.lighting_json_sources(lj)
        if args.blend or args.script or el.build_scripts():
            objects()
            sources += cs.scene_light_sources()
        res = cs.check_lights(spec, sources)
        for note in notes:
            res.add("exposure", checks.WARN, note)
        return res
    if name == "images":
        entries, source = cs.discover_images(el, args.images_dir)
        res = cs.check_images(entries, el.path("approved"), min_width=args.min_width)
        if res.status != checks.SKIP:
            res.items.insert(0, {"name": "source", "status": checks.PASS, "message": os.path.relpath(str(source), el.dir)})
        return res
    if name == "roundtrip":
        fbx = args.fbx
        if not fbx:
            found = sorted(glob.glob(os.path.join(el.work, "export", "*.fbx")))
            fbx = found[0] if found else None
        if not fbx:
            objs, source = objects()
            if not objs:
                return checks.skipped("roundtrip", "no FBX in work/export and nothing to export")
            fbx = cs.export_for_roundtrip(objs, os.path.join(el.work, "export", "%s.fbx" % el.id), profile)
        return cs.check_roundtrip(fbx, spec, profile, args.tolerance, checks.parse_expect(args.expect))
    raise ValueError(name)


def cmd_check(args):
    el = checks.Element(args.dir)
    _spec_level(el)
    names = list(checks.CHECKS) if args.which == "all" else [args.which]
    needs_spec = {"mesh", "maps", "lights", "roundtrip"}
    state, results = {}, []
    for name in names:
        try:
            if name == "provenance":
                res = checks.check_provenance(el)
            elif name == "literals":
                res = checks.check_literals(el, args.files)
            elif name == "schemas":
                res = checks.check_schemas(el)
            elif name in needs_spec and el.spec is None:
                res = checks.skipped(name, "no spec.json in %s" % el.dir)
            else:
                res = _blender_check(name, el, args, state)
        except Exception as exc:  # noqa: BLE001 - recorded as a failed check, not a crash
            import traceback

            traceback.print_exc()
            res = checks.Check(name)
            res.add("error", checks.FAIL, "%s: %s" % (type(exc).__name__, exc))
        res.name = name
        res.command = "rk check %s --dir %s" % (name, _display_path(el.dir))
        results.append(res)
    for res in results:
        print("%-10s %s (%s)" % (res.name, res.status.upper(), res.summary()))
        for item in res.items:
            if item["status"] in (checks.FAIL, checks.WARN):
                print("  %-4s %s: %s" % (item["status"], item["name"], item.get("message", "")))
    doc = None if args.no_write else checks.write_checks(el, results)
    bad = [r.name for r in results if r.status == checks.FAIL or (args.strict and r.status == checks.WARN)]
    return {
        "which": args.which,
        "ok": not bad,
        "failed": bad,
        "results": {r.name: r.status for r in results},
        "checks_json": None if doc is None else el.path("checks.json"),
    }


def main(argv=None):
    if argv is None:
        argv = contract.script_args() if "--" in sys.argv else sys.argv[1:]
    args = _parser().parse_args(argv)
    if getattr(args, "project", None):
        os.environ["REALISM_PROJECT"] = os.path.abspath(args.project)
    if getattr(args, "level", None):
        os.environ["REALISM_LEVEL"] = args.level
    fn = {"sample": cmd_sample, "bake": cmd_bake, "describe": cmd_describe, "check": cmd_check, "compile-recipe": cmd_compile_recipe, "views": cmd_views, "microsurface": cmd_microsurface, "macro": cmd_macro, "compare": cmd_compare, "printed": cmd_printed, "space": cmd_space}[args.cmd]
    payload = contract.run("rk_" + args.cmd.replace("-", "_"), fn, args)
    if payload.get("ok") is False and contract.in_background():
        sys.exit(1)


if __name__ in ("__main__", "<run_path>") or "bpy" in sys.modules:
    main()
