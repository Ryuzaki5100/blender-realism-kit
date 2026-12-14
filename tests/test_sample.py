import json
import os

from helpers import check, project, tmpdir

from realism_kit import __version__, bake, sample


def _quick(out, **kw):
    return sample.sample(
        "carpet_loop", out, resolution=(64, 64), samples=6, denoise=False, **kw
    )


def test_carpet_sample_three_pngs_and_manifest():
    project()
    out = tmpdir()
    man = _quick(out, corner=False, params={"pile": 1.2}, wear={"stain": 0.2})
    pngs = [f for f in os.listdir(out) if f.endswith(".png")]
    check(len(pngs) == 3, pngs)
    for f in man["files"]:
        check(os.path.getsize(os.path.join(out, f["path"])) > 0, f)
    check([f["distance_m"] for f in man["files"]] == [6.75, 2.25, 0.675])
    check([round(f["distance_units"], 4) for f in man["files"]] == [30.0, 10.0, 3.0], man["files"])
    with open(os.path.join(out, "manifest.json")) as fh:
        disk = json.load(fh)
    check(disk["kit"]["version"] == __version__)
    check(disk["subject"]["builder"] == "carpet_loop" and disk["subject"]["params"] == {"pile": 1.2})
    check(disk["subject"]["wear"] == {"stain": 0.2})
    check(disk["light"]["kelvin"] == 6500.0 and disk["light"]["power_w"] > 0)
    check(disk["render"]["view_transform"] in ("AgX", "Filmic", "Standard"))
    check(disk["render"]["resolution"] == [64, 64] and disk["project"]["metresPerUnit"] == 0.225)
    check("commit" in disk["kit"])


def test_corner_sample_adds_three_more_views():
    project()
    out = tmpdir()
    man = _quick(out, corner=True)
    views = [f["view"] for f in man["files"]]
    check(views == ["flat"] * 3 + ["corner"] * 3, views)
    check(len([f for f in os.listdir(out) if f.endswith(".png")]) == 6)


def test_sample_looks_the_same_at_any_unit_scale():
    means = []
    for mpu in (0.225, 0.305):
        project(mpu)
        out = tmpdir()
        man = _quick(out, corner=False, distances_m=(2.25,))
        means.append(bake._load(os.path.join(out, man["files"][0]["path"])))
    diff = abs(means[0] - means[1]).mean()
    check(diff < 0.01, "images differ by %.4f between 0.225 and 0.305 m per unit" % diff)
