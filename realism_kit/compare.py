"""compare: machine metrics of a candidate image crop against reference crops (numpy only, no models).

    rk compare --candidate render.png [--cand-crop x,y,w,h] [--cand-mpp 0.0015]
               --ref photo.jpg [--ref-crop x,y,w,h] [--ref-mpp 0.002]   (--ref repeats; crop / mpp align by position)
               [--previous round1.compare.json] [--out round2.compare.json]

The gate that runs BEFORE the vision critic (prompts/07-critique.md). It answers one question per
metric: how far is the candidate from the references, at the same texel density and exposure?

Matching (always reported in the output, never silent):
  1. each image is cropped to its box (pixels, top-left origin);
  2. both sides are resampled by area averaging to the same metres per pixel (the coarser of the two,
     so no detail is invented). With no mpp for a side the pixel scale is ASSUMED equal and
     ``scaleMatched`` is false;
  3. both are centre-cropped to the same square (at most ``size`` px);
  4. the candidate is scaled in linear light so its median luminance equals the reference's.
Metrics run per reference; the per-metric distance is the mean over references.

Metrics (distance 0 = same; ``norm`` = distance / scale, 1.0 = clearly different):
  lab_mean     CIELAB mean, delta-E76 of the means                        wrong colour
  lab_spread   mean |log2| ratio of the L / a / b standard deviations      flat or over-varied tone
  spec_slope   |difference| of the luminance radial power-spectrum slope    wrong scale mix of detail
  band_energy  mean |log2| ratio of octave-band amplitudes                 detail missing at a scale
  lbp          Jensen-Shannon distance of local-binary-pattern histograms   wrong micro-texture
  orientation  JS distance of gradient-orientation histograms (rotation    straight grids, wrong grain
               sensitive: crop reference and candidate with rows aligned)
  repetition   |difference| of the strongest autocorrelation side peak     tiling, regular lattices
  edges        mean |log2| ratio of gradient percentiles p50 p90 p99 p99.9 razor-sharp or mushy edges
  flatness     mean |log2| ratio of luminance std after 4x and 8x downsample  flat at distance

Learned metrics (DINO, CLIP, LPIPS, DISTS) are a pluggable slot: reported "not available" until a
model is installed with the owner's approval. Nothing is downloaded here.

Gate (``--previous``): a round PASSES only if the combined distance decreased by more than ``GATE_MIN_GAIN``
and no metric's normalised distance rose by more than ``GATE_TOLERANCE``. Both numbers are in the output.
"""

import hashlib
import json
import math
import os

import numpy as np

from realism_kit import pngio

SCHEMA_VERSION = 1
MAX_SIZE = 512
MIN_SIZE = 64
GATE_TOLERANCE = 0.10  # one metric may get worse by this much (normalised units) and the round can still pass
GATE_MIN_GAIN = 0.01  # combined normalised distance must fall by at least this
UNCHANGED_BAND = 0.02  # |change| below this is reported "same"

# name -> (scale, weight, what a high value catches)
METRICS = {
    "lab_mean": (10.0, 1.0, "wrong colour"),
    "lab_spread": (1.0, 1.0, "flat or over-varied tone"),
    "spec_slope": (1.0, 1.0, "wrong mix of fine and coarse detail"),
    "band_energy": (1.0, 1.5, "detail missing or excess at a physical scale"),
    "lbp": (0.25, 1.0, "wrong micro-texture"),
    "orientation": (0.25, 0.5, "straight grid or wrong grain direction"),
    "repetition": (0.3, 1.0, "tiling or a regular lattice"),
    "edges": (1.0, 1.0, "razor-sharp (or mushy) edges"),
    "flatness": (1.0, 1.5, "flat at distance"),
}

LEARNED = {
    "dino": "DINOv2 feature distance",
    "clip": "CLIP image embedding distance",
    "lpips": "LPIPS perceptual distance",
    "dists": "DISTS structure and texture distance",
}
_learned_plugins = {}


def register_learned(name, fn):
    """Install a learned metric: ``fn(cand_rgb, ref_rgb) -> float`` (0 = same). Only call this once the owner has
    approved the model download; nothing in the kit fetches weights."""
    if name not in LEARNED:
        raise ValueError("unknown learned metric %r (one of %s)" % (name, sorted(LEARNED)))
    _learned_plugins[name] = fn


# ---------------------------------------------------------------- image loading, colour, resampling


def load_image(path):
    """``(h, w, 3)`` sRGB floats 0..1, row 0 = TOP. PNG with the kit reader; other formats through Blender."""
    if path.lower().endswith(".png"):
        arr, _ = pngio.read_png(path)
        arr = arr[::-1]
    else:
        try:
            import bpy
        except ImportError:
            raise RuntimeError("%s: only PNG can be read without Blender (convert it, or run through bin/rk)" % path)
        img = bpy.data.images.load(path, check_existing=False)
        try:
            img.colorspace_settings.name = "sRGB"
            w, h, c = img.size[0], img.size[1], img.channels
            px = np.empty(w * h * c, dtype=np.float32)
            img.pixels.foreach_get(px)
            arr = px.reshape(h, w, c).astype(np.float64)[::-1]
        finally:
            bpy.data.images.remove(img)
    if arr.shape[2] == 1:
        arr = np.repeat(arr, 3, axis=2)
    elif arr.shape[2] == 2:
        arr = np.repeat(arr[..., :1], 3, axis=2)
    return np.ascontiguousarray(arr[..., :3])


def srgb_to_linear(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


_M = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
_WHITE = np.array([0.95047, 1.0, 1.08883])


def linear_to_lab(lin):
    xyz = lin @ _M.T / _WHITE
    f = np.where(xyz > 216 / 24389, np.cbrt(xyz), (24389 / 27 * xyz + 16) / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], axis=-1)


def luminance_Y(lin):
    return lin @ _M[1]


def _area_axis(a, axis, new_n):
    """Area-average resample along one axis (exact box filter when shrinking, linear when growing)."""
    n = a.shape[axis]
    if new_n == n:
        return a
    a = np.moveaxis(a, axis, 0)
    c = np.concatenate([np.zeros((1,) + a.shape[1:]), np.cumsum(a, axis=0)], axis=0)
    edges = np.linspace(0.0, n, new_n + 1)
    i = np.minimum(np.floor(edges).astype(int), n - 1)
    f = (edges - i).reshape((-1,) + (1,) * (a.ndim - 1))
    val = c[i] + f * (c[np.minimum(i + 1, n)] - c[i])
    out = np.diff(val, axis=0) / np.diff(edges).reshape((-1,) + (1,) * (a.ndim - 1))
    return np.moveaxis(out, 0, axis)


def resample(img, factor):
    """Scale an ``(h, w, c)`` image by ``factor`` (<1 shrinks) with area averaging."""
    h, w = img.shape[:2]
    nh, nw = max(1, int(round(h * factor))), max(1, int(round(w * factor)))
    return _area_axis(_area_axis(img, 0, nh), 1, nw)


def crop(img, box):
    if box is None:
        return img
    x, y, w, h = box
    H, W = img.shape[:2]
    if x < 0 or y < 0 or w < 1 or h < 1 or x + w > W or y + h > H:
        raise ValueError("crop %s outside the %dx%d image" % (list(box), W, H))
    return img[y : y + h, x : x + w]


def centre_square(img, s):
    h, w = img.shape[:2]
    y, x = (h - s) // 2, (w - s) // 2
    return img[y : y + s, x : x + s]


def match_pair(cand, ref, cand_mpp=None, ref_mpp=None, size=MAX_SIZE):
    """Return ``(cand_srgb, ref_srgb, info)``: same scale, same square size, candidate exposure matched."""
    info = {"scaleMatched": cand_mpp is not None and ref_mpp is not None, "candidateMpp": cand_mpp, "referenceMpp": ref_mpp}
    if info["scaleMatched"]:
        target = max(cand_mpp, ref_mpp)  # the coarser side sets the density; the finer one is averaged down
        cand = resample(cand, cand_mpp / target)
        ref = resample(ref, ref_mpp / target)
        info["targetMpp"] = target
    else:
        info["targetMpp"] = None
    s = min(cand.shape[0], cand.shape[1], ref.shape[0], ref.shape[1], size)
    if s < MIN_SIZE:
        raise ValueError("after matching only %d px square is left (need %d): use bigger crops or a finer scale" % (s, MIN_SIZE))
    cand, ref = centre_square(cand, s), centre_square(ref, s)
    lc, lr = srgb_to_linear(cand), srgb_to_linear(ref)
    mc, mr = float(np.median(luminance_Y(lc))), float(np.median(luminance_Y(lr)))
    gain = mr / mc if mc > 1e-6 else 1.0
    cand = linear_to_srgb(lc * gain)
    info.update({"size": int(s), "exposureNormalised": True, "exposureGain": round(gain, 4), "medianYCandidate": round(mc, 4), "medianYReference": round(mr, 4)})
    return cand, ref, info


# ---------------------------------------------------------------- feature extraction


def _lstar(srgb):
    """Perceptual luminance (L*/100) of an sRGB image, the signal for every texture metric."""
    return linear_to_lab(srgb_to_linear(srgb))[..., 0] / 100.0


def radial_psd(g):
    """Radially averaged power of a Hann-windowed square signal. Returns ``(k, power)`` for k = 1..S/2 cycles."""
    s = g.shape[0]
    win = np.outer(np.hanning(s), np.hanning(s))
    f = np.fft.fft2((g - g.mean()) * win)
    p = (np.abs(f) ** 2) / (s * s * np.sum(win**2))
    ky = np.fft.fftfreq(s) * s
    r = np.rint(np.hypot(*np.meshgrid(ky, ky, indexing="ij"))).astype(int)
    sums = np.bincount(r.ravel(), weights=p.ravel(), minlength=s)
    counts = np.bincount(r.ravel(), minlength=s)
    kmax = s // 2
    return np.arange(1, kmax + 1), sums[1 : kmax + 1] / np.maximum(counts[1 : kmax + 1], 1), sums[1 : kmax + 1]


def spectrum_features(g):
    k, mean_p, ring_sum = radial_psd(g)
    sel = (k >= 2) & (k <= max(4, len(k) // 2))
    slope = float(np.polyfit(np.log(k[sel]), np.log(mean_p[sel] + 1e-18), 1)[0])
    edges = [1]
    while edges[-1] * 2 <= len(k):
        edges.append(edges[-1] * 2)
    bands = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        bands.append(math.sqrt(float(ring_sum[(k >= lo) & (k < hi)].sum())))  # amplitude (L*/100 units) in the octave
    return {"slope": slope, "bandEdgesCyc": edges, "bandAmplitude": bands}


def lbp_hist(g):
    """256-bin histogram of 8-neighbour local binary patterns, at full and half resolution (averaged)."""
    hists = []
    for gg in (g, _area_axis(_area_axis(g[..., None], 0, g.shape[0] // 2), 1, g.shape[1] // 2)[..., 0]):
        c = gg[1:-1, 1:-1]
        code = np.zeros(c.shape, dtype=np.int64)
        shifts = [(-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1)]
        h, w = gg.shape
        for bit, (dy, dx) in enumerate(shifts):
            nb = gg[1 + dy : h - 1 + dy, 1 + dx : w - 1 + dx]
            code |= (nb >= c + 1e-4).astype(np.int64) << bit
        hists.append(np.bincount(code.ravel(), minlength=256) / code.size)
    return np.mean(hists, axis=0)


def gradients(g):
    gx = (g[:-2, 2:] + 2 * g[1:-1, 2:] + g[2:, 2:]) - (g[:-2, :-2] + 2 * g[1:-1, :-2] + g[2:, :-2])
    gy = (g[2:, :-2] + 2 * g[2:, 1:-1] + g[2:, 2:]) - (g[:-2, :-2] + 2 * g[:-2, 1:-1] + g[:-2, 2:])
    return gx / 8.0, gy / 8.0


def orientation_hist(g, bins=18):
    gx, gy = gradients(g)
    mag = np.hypot(gx, gy)
    ang = np.mod(np.arctan2(gy, gx), math.pi)
    h = np.bincount(np.minimum((ang / math.pi * bins).astype(int), bins - 1).ravel(), weights=mag.ravel(), minlength=bins)
    return h / max(h.sum(), 1e-12)


def edge_percentiles(g):
    gx, gy = gradients(g)
    mag = np.hypot(gx, gy).ravel()
    return {name: float(np.percentile(mag, q)) for name, q in (("p50", 50), ("p90", 90), ("p99", 99), ("p99_9", 99.9))}


def repetition(g, mpp=None):
    """Strongest side peak of the (overlap-normalised) autocorrelation: ~0 for noise, ~1 for a lattice."""
    s = g.shape[0]
    a = g - g.mean()
    f = np.fft.rfft2(a, s=(2 * s, 2 * s))
    ac = np.fft.fftshift(np.fft.irfft2(np.abs(f) ** 2, s=(2 * s, 2 * s)))
    ys = np.arange(-s, s)
    ov = np.outer(s - np.abs(ys), s - np.abs(ys)).astype(float)
    ac = np.where(ov > 0, ac / np.maximum(ov, 1), 0.0)
    ac /= max(ac[s, s], 1e-18)
    half = s // 2
    sub = ac[s - half : s + half + 1, s - half : s + half + 1]
    yy, xx = np.meshgrid(np.arange(-half, half + 1), np.arange(-half, half + 1), indexing="ij")
    rr = np.hypot(yy, xx)
    prof = np.array([sub[(rr >= r) & (rr < r + 1)].mean() for r in range(half)])
    below = np.nonzero(prof < 0.2)[0]
    r0 = max(3.0, float(below[0]) + 1.0) if len(below) else float(half)
    pad = np.pad(sub, 1, constant_values=-1.0)
    is_peak = np.ones(sub.shape, dtype=bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy or dx:
                is_peak &= sub >= pad[1 + dy : 1 + dy + sub.shape[0], 1 + dx : 1 + dx + sub.shape[1]]
    cand = is_peak & (rr >= r0) & (rr <= half)
    if not cand.any():
        return {"peak": 0.0, "lagPx": None, "lagM": None, "exclusionPx": r0}
    idx = np.argmax(np.where(cand, sub, -9.0))
    peak, lag = float(sub.flat[idx]), float(rr.flat[idx])
    return {"peak": max(peak, 0.0), "lagPx": round(lag, 2), "lagM": None if mpp is None else round(lag * mpp, 5), "exclusionPx": round(r0, 2)}


def flatness(g, factors=(4, 8)):
    out = {}
    for f in factors:
        n = g.shape[0] // f
        if n < 8:
            out["x%d" % f] = None
            continue
        d = _area_axis(_area_axis(g[..., None], 0, n), 1, n)[..., 0]
        out["x%d" % f] = float(d.std())
    return out


def features(srgb, mpp=None):
    lab = linear_to_lab(srgb_to_linear(srgb))
    g = lab[..., 0] / 100.0
    return {
        "labMean": [float(lab[..., i].mean()) for i in range(3)],
        "labStd": [float(lab[..., i].std()) for i in range(3)],
        "spectrum": spectrum_features(g),
        "lbp": lbp_hist(g),
        "orientation": orientation_hist(g),
        "edges": edge_percentiles(g),
        "repetition": repetition(g, mpp),
        "flatness": flatness(g),
    }


# ---------------------------------------------------------------- distances


def js_distance(p, q):
    """Jensen-Shannon distance (base 2, 0..1) of two histograms."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    m = 0.5 * (p + q)

    def kl(a, b):
        nz = a > 0
        return float(np.sum(a[nz] * np.log2(a[nz] / b[nz])))

    return math.sqrt(max(0.0, 0.5 * kl(p, m) + 0.5 * kl(q, m)))


def _lr(a, b, floor):
    return abs(math.log2((a + floor) / (b + floor)))


def distances(fc, fr):
    """Raw per-metric distances between two feature sets, plus readable detail."""
    d, detail = {}, {}
    d["lab_mean"] = float(np.linalg.norm(np.array(fc["labMean"]) - np.array(fr["labMean"])))
    ratios = [(c + 0.5) / (r + 0.5) for c, r in zip(fc["labStd"], fr["labStd"])]
    d["lab_spread"] = float(np.mean([abs(math.log2(x)) for x in ratios]))
    detail["lab_spread"] = {"stdRatioLab": [round(x, 3) for x in ratios]}
    d["spec_slope"] = abs(fc["spectrum"]["slope"] - fr["spectrum"]["slope"])
    detail["spec_slope"] = {"candidate": round(fc["spectrum"]["slope"], 3), "reference": round(fr["spectrum"]["slope"], 3)}
    bc, br = fc["spectrum"]["bandAmplitude"], fr["spectrum"]["bandAmplitude"]
    n = min(len(bc), len(br))
    d["band_energy"] = float(np.mean([_lr(bc[i], br[i], 1e-4) for i in range(n)]))
    detail["band_energy"] = {"bandEdgesCyc": fc["spectrum"]["bandEdgesCyc"][: n + 1], "ratioCandOverRef": [round((bc[i] + 1e-4) / (br[i] + 1e-4), 3) for i in range(n)]}
    d["lbp"] = js_distance(fc["lbp"], fr["lbp"])
    d["orientation"] = js_distance(fc["orientation"], fr["orientation"])
    d["repetition"] = abs(fc["repetition"]["peak"] - fr["repetition"]["peak"])
    detail["repetition"] = {"candidatePeak": round(fc["repetition"]["peak"], 3), "referencePeak": round(fr["repetition"]["peak"], 3), "candidateLagPx": fc["repetition"]["lagPx"], "referenceLagPx": fr["repetition"]["lagPx"]}
    ek = ("p50", "p90", "p99", "p99_9")
    d["edges"] = float(np.mean([_lr(fc["edges"][k], fr["edges"][k], 1e-3) for k in ek]))
    detail["edges"] = {"candidate": {k: round(fc["edges"][k], 4) for k in ek}, "reference": {k: round(fr["edges"][k], 4) for k in ek}}
    fl = [_lr(fc["flatness"][k], fr["flatness"][k], 2e-3) for k in fc["flatness"] if fc["flatness"][k] is not None and fr["flatness"].get(k) is not None]
    d["flatness"] = float(np.mean(fl)) if fl else None
    detail["flatness"] = {"candidate": fc["flatness"], "reference": fr["flatness"]}
    return d, detail


def normalise(d):
    return {k: (None if v is None else v / METRICS[k][0]) for k, v in d.items()}


def combine(norm, advisory=()):
    ws = [(METRICS[k][1], v) for k, v in norm.items() if v is not None and k not in advisory]
    return sum(w * v for w, v in ws) / sum(w for w, _ in ws)


def learned_slots(cand, ref_list):
    out = {}
    for name, label in LEARNED.items():
        fn = _learned_plugins.get(name)
        if fn is None:
            out[name] = {"available": False, "reason": "not available (needs model download, owner approval)", "metric": label}
        else:
            out[name] = {"available": True, "metric": label, "distance": float(np.mean([fn(cand, r) for r in ref_list]))}
    return out


# ---------------------------------------------------------------- the round


def compare(cand_img, refs, cand_box=None, cand_mpp=None, size=MAX_SIZE, previous=None, meta=None, advisory=()):
    """``refs``: list of dicts ``{"img", "box", "mpp", "name"}``. Returns the result document."""
    cand_crop = crop(cand_img, cand_box)
    per_ref, matched_pairs = [], []
    for i, r in enumerate(refs):
        rc = crop(r["img"], r.get("box"))
        c, rr, info = match_pair(cand_crop, rc, cand_mpp, r.get("mpp"), size)
        fc, fr = features(c, info["targetMpp"]), features(rr, info["targetMpp"])
        raw, detail = distances(fc, fr)
        per_ref.append({"reference": r.get("name", "ref%d" % i), "matching": info, "distance": {k: (None if v is None else round(v, 4)) for k, v in raw.items()}, "detail": detail, "_raw": raw})
        matched_pairs.append((c, rr))
    raw_mean = {}
    for k in METRICS:
        vals = [p["_raw"][k] for p in per_ref if p["_raw"][k] is not None]
        raw_mean[k] = float(np.mean(vals)) if vals else None
    for p in per_ref:
        del p["_raw"]
    norm = normalise(raw_mean)
    advisory = [k for k in advisory if k in METRICS]
    combined = combine(norm, advisory)
    doc = {
        "schemaVersion": SCHEMA_VERSION,
        "tool": "rk compare",
        "inputs": meta or {},
        "matching": {
            "scaleMatched": all(p["matching"]["scaleMatched"] for p in per_ref),
            "exposureNormalised": True,
            "note": "per reference: crop, area-resample to the coarser mpp, centre square, candidate median luminance scaled to the reference (linear light)",
        },
        "perReference": per_ref,
        "metrics": {
            k: {"distance": None if raw_mean[k] is None else round(raw_mean[k], 4), "scale": METRICS[k][0], "weight": METRICS[k][1], "norm": None if norm[k] is None else round(norm[k], 4), "catches": METRICS[k][2], **({"advisory": True} if k in advisory else {})}
            for k in METRICS
        },
        "learned": learned_slots(matched_pairs[0][0] if matched_pairs else None, [r for _, r in matched_pairs]),
        "combined": round(combined, 4),
        "advisory": advisory,
        "gate": {"tolerance": GATE_TOLERANCE, "minGain": GATE_MIN_GAIN, "status": "baseline", "reason": "no --previous: nothing to compare against"},
        "previous": None,
    }
    if previous is not None:
        doc["previous"], doc["gate"] = compare_rounds(previous, doc)
    return doc


def settings_key(doc):
    inp = doc.get("inputs", {})
    return json.dumps({"refs": [(r.get("sha256"), r.get("crop"), r.get("mpp")) for r in inp.get("references", [])], "cand_mpp": inp.get("candidate", {}).get("mpp"), "size": inp.get("size")}, sort_keys=True)


def effective_tolerance(combined_std):
    """Gate regression tolerance with ``--repeats``: the configured value, or twice the measured noise if larger."""
    return max(GATE_TOLERANCE, 2.0 * float(combined_std))


def compare_rounds(prev, cur, tolerance=None, tolerance_note=None):
    """Per-metric movement and the gate verdict. ``prev`` and ``cur`` are compare documents. ``tolerance`` is the
    effective regression tolerance (default ``GATE_TOLERANCE``; ``run`` raises it to twice the measured noise)."""
    tol = GATE_TOLERANCE if tolerance is None else tolerance
    rows, warnings, regressed = {}, [], []
    if settings_key(prev) != settings_key(cur):
        warnings.append("references, crops, scale or size differ from the previous round: the distances are not strictly comparable")
    for k in METRICS:
        a, b = prev["metrics"].get(k, {}).get("norm"), cur["metrics"][k]["norm"]
        if a is None or b is None:
            rows[k] = {"before": a, "after": b, "change": None, "moved": "n/a"}
            continue
        ch = b - a
        moved = "closer" if ch < -UNCHANGED_BAND else ("farther" if ch > UNCHANGED_BAND else "same")
        rows[k] = {"before": a, "after": b, "change": round(ch, 4), "moved": moved}
        if ch > tol and not cur["metrics"][k].get("advisory"):
            regressed.append(k)
    prev_combined = prev["combined"]
    adv_cur, adv_prev = sorted(cur.get("advisory") or []), sorted(prev.get("advisory") or [])
    if adv_cur != adv_prev:
        # the totals were made with different metric sets: recompute the old one with the current set
        norms = {k: m.get("norm") for k, m in prev["metrics"].items()}
        prev_combined = combine(norms, adv_cur)
        warnings.append("previous round used advisory set %s, this one %s: its combined distance was recomputed with the current set (%.4f -> %.4f)" % (adv_prev, adv_cur, prev["combined"], prev_combined))
    gain = prev_combined - cur["combined"]
    ok = gain >= GATE_MIN_GAIN and not regressed
    reasons = []
    if gain < GATE_MIN_GAIN:
        reasons.append("combined distance did not fall (%.4f -> %.4f, need a gain of at least %.2f)" % (prev_combined, cur["combined"], GATE_MIN_GAIN))
    if regressed:
        reasons.append("regressed beyond tolerance %.3f: %s" % (tol, ", ".join(regressed)))
    gate = {"tolerance": tol, "toleranceConfigured": GATE_TOLERANCE, "toleranceNote": tolerance_note or "configured GATE_TOLERANCE", "minGain": GATE_MIN_GAIN, "status": "pass" if ok else "fail", "reason": "; ".join(reasons) or "combined distance fell and no metric regressed beyond tolerance", "combinedBefore": round(prev_combined, 4), "combinedBeforeAsReported": prev["combined"], "combinedAfter": cur["combined"], "regressed": regressed, "warnings": warnings}
    return {"metrics": rows}, gate


# ---------------------------------------------------------------- CLI side


def noise_estimate(cand_img, ref_items, box, cand_mpp, size, advisory, repeats, seed=7):
    """Metric noise from the crop alone: the same comparison on ``repeats`` crops of 90 percent of the
    area, jittered (seeded) inside the candidate crop. Std of each normalised metric and of the combined
    distance. (A re-render with another seed would add sampler noise on top; pass renders as --candidate
    one by one for that.)"""
    rs = np.random.RandomState(seed)
    H, W = cand_img.shape[:2]
    x0, y0, w0, h0 = box if box else (0, 0, W, H)
    cw, ch = max(8, int(w0 * 0.9)), max(8, int(h0 * 0.9))
    norms, combs = [], []
    for _ in range(repeats):
        x = x0 + int(rs.rand() * (w0 - cw))
        y = y0 + int(rs.rand() * (h0 - ch))
        d = compare(cand_img, ref_items, (x, y, cw, ch), cand_mpp, size, None, None, advisory)
        norms.append({k: v["norm"] for k, v in d["metrics"].items()})
        combs.append(d["combined"])
    std = {}
    for k in norms[0]:
        vals = [n[k] for n in norms if n[k] is not None]
        std[k] = round(float(np.std(vals)), 4) if vals else None
    return {"repeats": repeats, "method": "crop jitter, 90 percent area, seed %d" % seed, "combinedStd": round(float(np.std(combs)), 4), "combinedMean": round(float(np.mean(combs)), 4), "metricStd": std}


def _box(text):
    if text is None:
        return None
    parts = [int(float(x)) for x in text.split(",")]
    if len(parts) != 4:
        raise ValueError("a crop is x,y,w,h in pixels from the top-left, got %r" % text)
    return tuple(parts)


def _align(values, n, name):
    if not values:
        return [None] * n
    if len(values) == 1:
        return values * n
    if len(values) != n:
        raise ValueError("%s given %d times for %d references (give it once, or once per reference)" % (name, len(values), n))
    return values


def _sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def run(candidate, refs, cand_crop=None, cand_mpp=None, ref_crops=(), ref_mpps=(), previous=None, out=None, size=MAX_SIZE, advisory=(), repeats=1):
    if not refs:
        raise ValueError("give at least one --ref")
    boxes = _align([_box(b) for b in ref_crops], len(refs), "--ref-crop")
    mpps = _align([float(m) for m in ref_mpps], len(refs), "--ref-mpp")
    prev_doc = json.load(open(previous)) if previous else None
    ref_items = [{"img": load_image(p), "box": b, "mpp": m, "name": os.path.basename(p)} for p, b, m in zip(refs, boxes, mpps)]
    meta = {
        "candidate": {"path": candidate, "sha256": _sha(candidate), "crop": list(_box(cand_crop)) if cand_crop else None, "mpp": cand_mpp},
        "references": [{"path": p, "sha256": _sha(p), "crop": list(b) if b else None, "mpp": m} for p, b, m in zip(refs, boxes, mpps)],
        "size": size,
        "previous": previous,
    }
    cand_img = load_image(candidate)
    doc = compare(cand_img, ref_items, _box(cand_crop), cand_mpp, size, prev_doc, meta, advisory)
    if repeats and repeats > 1:
        doc["noise"] = noise_estimate(cand_img, ref_items, _box(cand_crop), cand_mpp, size, advisory, repeats)
        tol = effective_tolerance(doc["noise"]["combinedStd"])
        note = ("effective tolerance %.3f = max(configured %.2f, 2 x measured noise %.3f over %d jittered crops)"
                % (tol, GATE_TOLERANCE, doc["noise"]["combinedStd"], repeats))
        if prev_doc is not None:
            doc["previous"], doc["gate"] = compare_rounds(prev_doc, doc, tol, note)
        doc["noise"]["effectiveTolerance"] = round(tol, 4)
        doc["noise"]["toleranceRule"] = "max(configured %.2f, 2 x combined noise std)" % GATE_TOLERANCE
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, "w") as fh:
            json.dump(doc, fh, indent=2)
            fh.write("\n")
    return doc


def summary(doc):
    """The human text: matching, a metric table, the gate."""
    m = doc["matching"]
    lines = ["rk compare: %d reference(s); scale %s; exposure normalised (median luminance, linear light)" % (len(doc["perReference"]), "matched" if m["scaleMatched"] else "NOT matched (no mpp given: pixel scale assumed equal)")]
    for p in doc["perReference"]:
        i = p["matching"]
        lines.append("  %-34s size %3d px  exposure gain x%.3f  target %s m/px" % (p["reference"], i["size"], i["exposureGain"], i["targetMpp"]))
    lines.append("")
    lines.append("%-12s %9s %7s   %s" % ("metric", "distance", "norm", "catches" + ("          vs previous" if doc["previous"] else "")))
    for k, v in doc["metrics"].items():
        row = "%-12s %9s %7s   %-44s" % (k + ("*" if v.get("advisory") else ""), "n/a" if v["distance"] is None else "%.4f" % v["distance"], "n/a" if v["norm"] is None else "%.3f" % v["norm"], v["catches"])
        if doc["previous"]:
            pm = doc["previous"]["metrics"][k]
            row += " %s%s" % (pm["moved"], "" if pm["change"] is None else " (%+.3f)" % pm["change"])
        lines.append(row)
    for k, v in doc["learned"].items():
        lines.append("%-12s %s" % (k, "%.4f" % v["distance"] if v["available"] else v["reason"]))
    lines.append("")
    if doc.get("noise"):
        lines.append("noise over %d jittered crops: combined std %.4f; largest metric std %.3f" % (doc["noise"]["repeats"], doc["noise"]["combinedStd"], max([v for v in doc["noise"]["metricStd"].values() if v is not None] or [0.0])))
    if doc.get("advisory"):
        lines.append("* advisory (%s): shown, left out of the combined distance and the gate" % ", ".join(doc["advisory"]))
    if doc.get("noise") and "effectiveTolerance" in doc["noise"]:
        lines.append("gate tolerance: %.3f = %s%s" % (doc["noise"]["effectiveTolerance"], doc["noise"]["toleranceRule"],
                                                      " (raised above the configured %.2f by the noise)" % GATE_TOLERANCE if doc["noise"]["effectiveTolerance"] > GATE_TOLERANCE + 1e-9 else " (the configured value holds)"))
    lines.append("combined distance %.4f (0 = same; weighted mean of the norm column)" % doc["combined"])
    g = doc["gate"]
    lines.append("gate: %s. %s" % (g["status"].upper(), g["reason"]))
    for w in g.get("warnings", []):
        lines.append("warning: " + w)
    return "\n".join(lines)
