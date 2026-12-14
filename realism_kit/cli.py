"""Command line behind ``bin/rk``. Runs inside Blender (``blender -b --python cli.py -- <args>``).

    rk sample <builder> [--param k=v ...] [--wear k=v ...] [--palette '#hex,#hex'] [--tile-size-m M]
                        [--size-m 2.7] [--res 512] [--samples 64] [--no-corner] [--look NAME]
                        [--project FILE] --out DIR
    rk bake <builder> [--size 1024] [--maps color,normal,rough,metal] [--param k=v ...] [--stem S]
                        [--project FILE] --out DIR
    rk describe [builder]        builders, or one builder's params with defaults and ranges
    rk test                      (handled by bin/rk: runs tests/run.py)

Every command prints one ``RESULT <id> {json}`` line. Values of ``--param`` / ``--wear`` are parsed
as JSON when possible (``pile=1.2``, ``motif=chevron``).
"""

import argparse
import json
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from realism_kit import contract  # noqa: E402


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
        sp.add_argument("--out", required=True)

    s = sub.add_parser("sample")
    common(s)
    s.add_argument("--size-m", type=float, default=2.7)
    s.add_argument("--res", type=int, default=512)
    s.add_argument("--samples", type=int, default=64)
    s.add_argument("--no-corner", action="store_true")
    s.add_argument("--look", default=None)
    s.add_argument("--distances-m", default=None, help="comma-separated, default 6.75,2.25,0.675")
    b = sub.add_parser("bake")
    common(b)
    b.add_argument("--size", type=int, default=1024)
    b.add_argument("--maps", default="color,normal,rough,metal")
    b.add_argument("--stem", default=None)
    b.add_argument("--samples", type=int, default=32)
    d = sub.add_parser("describe")
    d.add_argument("builder", nargs="?")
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
    return {
        "manifest": os.path.join(manifest["out_dir"], "manifest.json"),
        "files": [os.path.join(manifest["out_dir"], f["path"]) for f in manifest["files"]],
    }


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


def cmd_describe(args):
    from realism_kit import materials

    if args.builder:
        return materials.describe(args.builder)
    return {"builders": {n: materials.describe(n)["doc"] for n in materials.builders()}}


def main(argv=None):
    args = _parser().parse_args(contract.script_args() if argv is None else argv)
    if getattr(args, "project", None):
        os.environ["REALISM_PROJECT"] = os.path.abspath(args.project)
    fn = {"sample": cmd_sample, "bake": cmd_bake, "describe": cmd_describe}[args.cmd]
    contract.run("rk_" + args.cmd, fn, args)


if __name__ in ("__main__", "<run_path>") or "bpy" in sys.modules:
    main()
