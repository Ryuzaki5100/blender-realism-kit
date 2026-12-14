"""printed: tileable PRINTED and MOULDED surfaces drawn in 2D (wallpaper rolls, acoustic ceiling tiles).

Where :mod:`microsurface` models 3D loops and renders them, these surfaces are flat prints and shallow
reliefs: a pattern printed on a roll, a fissured mineral-fibre tile in a T-bar grid. They are generated
directly as maps (numpy only, no Blender, seconds), in two halves like the carpet:

    rk printed build RECIPE --out DIR [--res 1024] [--stem S] [--seed N] [--set a.b=V]   structure maps
    rk printed colorize DIR --palette P.json [--set k=v]                                   colour only
    rk printed preview DIR --out OUT [--kind wall|ceiling]                                  eye-height renders
    rk printed describe

``build`` writes everything that is not a colour decision: ``<stem>_height`` (16 bit, metres between
``heightMinM`` and ``heightMinM + heightRangeM``), ``_normal`` (tangent, OpenGL), ``_rough``, ``_metal``
(zero: painted, printed, non-metal) and mask maps (printed ink coverage, seam gap / lift / dirt,
fissure depth, grid face...) plus ``manifest.json``. ``colorize`` turns the masks into ``_color.png``
from a palette, so the colour stays tunable without rebuilding (structure hashes untouched).

Every coordinate is in metres and every pattern is periodic over the tile: the tile wraps exactly, and
seams or tee joints sit ON the tile edge, so one tile of the texture is one roll width (wallpaper) or one
ceiling module (tile + half a tee on each side). Edges are anti-aliased by coverage of a signed distance
(``0.5 - d / texel``), so a 0.5 mm seam on a 0.52 mm texel is a one-pixel line, not an aliased one.

Kinds: ``wallpaper`` (``pattern``: ``chevron`` = vertical chain stripes with staggered double-chevron
columns; ``dots`` = quincunx lattice of small diamonds) and ``ceiling_tile`` (``vent.enabled`` adds a
louvred return grille). New kinds register in :data:`KINDS` (``fn(recipe, n) -> dict of arrays``).
"""

import json
import math
import os

import numpy as np

from . import kit_info, pngio
from .microsurface import (
    _merge,
    gaussian_blur_periodic,
    linear_to_srgb,
    luma,
    parse_colour,
    periodic_noise,
    resolve_refs,
)

WALLPAPER_DEFAULTS = {
    "kind": "wallpaper",
    "pattern": "chevron",
    "seed": 1214,
    "res": 1024,
    "rollWidthM": 0.53,
    "rolls": 1,
    "chevron": {
        "stripesPerRoll": 6,
        "repeatsPerRoll": 4,
        "chainWidthM": 0.034,
        "chainFilletM": 0.0012,
        "dashWidthM": 0.004,
        "dashHeightM": 0.007,
        "dashesPerRepeat": 3,
        "chevronSpanM": 0.056,
        "chevronRiseM": 0.028,
        "chevronStrokeM": 0.005,
        "chevronGapM": 0.009,
    },
    "dots": {"dotsPerRowPerRoll": 8, "rowsPerRoll": 16, "dotHalfDiagM": 0.0028, "haloM": 0.0035},
    "print": {"misregistrationM": [0.0002, 0.00015], "densityNoise": 0.07},
    "emboss": {"amplitudeM": 0.0001, "cellM": 0.0015, "grainCellM": 0.0006},
    "seams": {
        "gapWidthM": 0.0005,
        "gapDepthM": 0.0003,
        "liftHeightM": 0.0008,
        "liftWidthM": 0.003,
        "shadowWidthM": 0.004,
        "dirtBandM": 0.008,
        "segmentM": 0.25,
        "liftShare": 0.4,
        "paleEdgeM": 0.0006,
        "dropMatchErrM": [0.0, 0.003],
    },
    "yellowing": {"cellM": 0.18, "fineCellM": 0.06},
    "roughness": {"base": 0.70, "ink": 0.05, "grain": 0.04, "dirt": -0.05, "gap": 0.1, "shadow": 0.08},
    "heightMinM": -0.0005,
    "heightRangeM": 0.0025,
    "normalStrength": 2.0,
}

WALLPAPER_PALETTE = {
    "ground": [0.62, 0.55, 0.38],
    "stripe": [0.66, 0.60, 0.44],
    "chevron": [0.44, 0.47, 0.34],
    "dash": [0.40, 0.44, 0.33],
    "stripeOpacity": 0.9,
    "chevronOpacity": 0.85,
    "dashOpacity": 0.8,
    "rollToneAmp": 0.015,
    "yellowAmp": 0.02,
    "yellowBlue": 0.05,
    "printFade": 0.0,
    "dirtYellow": 0.0,
    "grainAmp": 0.015,
    "gapColour": [0.1, 0.08, 0.05],
    "gapOpacity": 0.8,
    "shadowDark": 0.18,
    "dirtDark": 0.07,
    "paleEdge": [0.72, 0.68, 0.55],
    "paleEdgeOpacity": 0.6,
    "targetY": None,
}

CEILING_DEFAULTS = {
    "kind": "ceiling_tile",
    "seed": 1214,
    "res": 1024,
    "moduleM": 0.6096,
    "gridFaceM": 0.0238,
    "gridProudM": 0.0007,
    "gridEdgeRadiusM": 0.001,
    "contactShadowM": 0.003,
    "revealM": 0.0015,
    "revealDropM": 0.0004,
    "fissure": {"coverage": 0.17, "lengthM": [0.002, 0.015], "widthM": [0.0007, 0.0022], "depthM": [0.0005, 0.002], "bendDeg": 35.0},
    "pinholes": {"perCm2": 0.75, "diameterM": [0.001, 0.0015], "depthM": 0.0015},
    "grain": {"cellM": 0.0007, "heightM": 0.0001},
    "mottle": {"cellM": 0.08, "fineCellM": 0.012},
    "vent": {"enabled": False, "sizeM": 0.4064, "frameM": 0.015, "slotM": 0.006, "pitchM": 0.014, "slotDepthM": 0.004, "slatDepthM": 0.001},
    "roughness": {"tile": 0.9, "grid": 0.38, "grain": 0.03, "fissure": 0.03, "frame": 0.4, "slat": 0.5},
    "heightMinM": -0.0045,
    "heightRangeM": 0.0055,
    "normalStrength": 1.5,
}

CEILING_PALETTE = {
    "tile": [0.68, 0.64, 0.5],
    "grid": [0.8, 0.79, 0.75],
    "frame": [0.76, 0.74, 0.68],
    "slat": [0.55, 0.52, 0.42],
    "slot": [0.04, 0.04, 0.035],
    "fissureDark": 0.35,
    "pinDark": 0.5,
    "contactDark": 0.22,
    "gridEdgeDark": 0.05,
    "mottleAmp": 0.02,
    "grainAmp": 0.025,
    "targetY": None,
}


def describe():
    """Recipe and palette documentation as data (``rk printed describe``)."""
    return {
        "wallpaper": {"recipe": WALLPAPER_DEFAULTS, "palette": WALLPAPER_PALETTE},
        "ceiling_tile": {"recipe": CEILING_DEFAULTS, "palette": CEILING_PALETTE},
        "notes": {
            "tile": "wallpaper tile = rolls x rollWidthM square (one roll = one seam on the tile edge); ceiling tile = moduleM square (tile + half a tee per edge)",
            "$spec": 'any number may be {"$spec": "/json/pointer", "pick": "value|mid|lo|hi"} into recipe.specFile',
            "palette colours": "hex sRGB string or a LINEAR [r, g, b] triple",
            "maps": "height 16 bit; normal OpenGL; rough and metal single-channel; masks and tone maps are data (linear)",
        },
    }


# ---- shared field helpers ----------------------------------------------------------------------------
def _grid(n, texel):
    """Pixel-centre coordinates in metres, ``(y, x)`` arrays, row 0 at the bottom."""
    ax = (np.arange(n, dtype=np.float64) + 0.5) * texel
    x, y = np.meshgrid(ax, ax)
    return x, y


def _cov(d, texel):
    """Anti-aliased coverage of a signed distance (negative inside): 1 inside, 0 outside, 1 texel ramp."""
    return np.clip(0.5 - d / texel, 0.0, 1.0)


def _unit_noise(n, sigma_px, rng):
    z = rng.standard_normal((n, n))
    if sigma_px > 0.3:
        z = gaussian_blur_periodic(z, sigma_px)
    z = z - z.mean()
    return z / max(float(z.std()), 1e-12)


def _smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _normal_from_height(h_m, texel, strength):
    """Tangent-space OpenGL normal (0..1 encoded) from a height in metres (periodic differences)."""
    dx = (np.roll(h_m, -1, axis=1) - np.roll(h_m, 1, axis=1)) / (2.0 * texel)
    dy = (np.roll(h_m, -1, axis=0) - np.roll(h_m, 1, axis=0)) / (2.0 * texel)
    nx, ny, nz = -strength * dx, -strength * dy, np.ones_like(dx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([0.5 + 0.5 * nx / ln, 0.5 + 0.5 * ny / ln, 0.5 + 0.5 * nz / ln], axis=-1)


def _count_px(width_m, texel):
    return width_m / texel


# ---- wallpaper ----------------------------------------------------------------------------------------
def _seam_fields(n, texel, x, y, r, rng):
    """Roll index per pixel, distance to the nearest roll edge (signed, + = right of the seam) and
    per-seam segment noise (rank uniform 0..1, rows x seams), all periodic."""
    s = r["seams"]
    rw, rolls = float(r["rollWidthM"]), int(r["rolls"])
    sidx = np.floor(x / rw + 0.5).astype(int) % rolls  # nearest seam index (seam k at x = k * rollW)
    dx = (x + rw / 2.0) % rw - rw / 2.0
    seg_px = float(s["segmentM"]) * 0.4 / texel
    f = np.fft.fftfreq(n)
    kern = np.exp(-2.0 * (np.pi * seg_px) ** 2 * f * f)
    seg = np.empty((rolls, n))
    seg2 = np.empty((rolls, n))
    for k in range(rolls):
        for arr in (seg, seg2):
            line = np.real(np.fft.ifft(np.fft.fft(rng.standard_normal(n)) * kern))
            ranks = np.empty(n)
            ranks[np.argsort(line)] = np.arange(n)
            arr[k] = ranks / max(n - 1, 1)
    rows = np.arange(n)[:, None]
    return sidx, dx, seg[sidx, rows], seg2[sidx, rows]


def wallpaper(r, n):
    """Maps of one wallpaper tile (``rolls`` roll widths square). Returns a dict of float arrays."""
    rng = np.random.default_rng(int(r["seed"]))
    rw, rolls = float(r["rollWidthM"]), int(r["rolls"])
    size = rw * rolls
    texel = size / n
    x, y = _grid(n, texel)
    sidx, dx, seg, seg2 = _seam_fields(n, texel, x, y, r, rng)
    roll = np.floor(x / rw).astype(int) % rolls
    xr = x - np.floor(x / rw) * rw  # x inside the roll, 0 at its left edge

    # per roll: tone offset and a drop-match error (a vertical shift of the printed pattern)
    lo, hi = r["seams"]["dropMatchErrM"]
    drop = rng.uniform(float(lo), float(hi), rolls)
    rtone = np.clip(rng.standard_normal(rolls) * 0.6, -1.0, 1.0)
    if rolls == 1:
        rtone[:] = 0.0
    ys = y + drop[roll]
    mrx, mry = (float(v) for v in r["print"]["misregistrationM"])

    ink1 = np.zeros((n, n))  # chevron + dashes, or dots
    ink2 = np.zeros((n, n))  # pale chain stripe, or dot halo
    ink3 = np.zeros((n, n))  # chain dashes
    pat = r["pattern"]
    if pat == "chevron":
        c = r["chevron"]
        pc = rw / float(c["stripesPerRoll"])
        pv = rw / float(c["repeatsPerRoll"])
        hw = float(c["chainWidthM"]) / 2.0
        xs = xr + hw  # seam on the edge of a chain stripe
        k = np.floor(xs / pc).astype(int)  # column (between stripe k and k+1)
        # chain stripe: pale band centred on every cell boundary, soft fillet
        lu = xs - np.round(xs / pc) * pc
        soft = max(float(c["chainFilletM"]), texel)
        ink2 = _cov((np.abs(lu) - hw) * (texel / soft), texel)
        # chain dashes: small diamonds down the centre, phase alternating per stripe
        j = np.round(xs / pc).astype(int)
        pd = pv / float(c["dashesPerRepeat"])
        yd = ys - mry + (j & 1) * pd / 2.0
        dv = (yd % pd) - pd / 2.0
        dw, dh = float(c["dashWidthM"]), float(c["dashHeightM"])
        lux = xs - mrx - np.round((xs - mrx) / pc) * pc
        dd = (np.abs(lux) / (dw / 2.0) + np.abs(dv) / (dh / 2.0) - 1.0) * (min(dw, dh) / 2.0) / math.sqrt(2.0)
        ink3 = _cov(dd, texel)
        # double chevron (arrowhead) in each cream column, half-dropped between neighbours
        cu = (xs - mrx) - (np.floor((xs - mrx) / pc) + 0.5) * pc
        yc = ys - mry - (k & 1) * pv / 2.0
        v = (yc % pv) - pv / 2.0
        half, rise = float(c["chevronSpanM"]) / 2.0, float(c["chevronRiseM"])
        slope = rise / half
        norm = math.sqrt(1.0 + slope * slope)
        stroke = float(c["chevronStrokeM"])
        gap = float(c["chevronGapM"])
        v1 = rise / 2.0 - slope * np.abs(cu)
        outside = np.abs(cu) - half
        d1 = np.maximum(np.abs(v - v1) / norm - stroke / 2.0, outside)
        d2 = np.maximum(np.abs(v - (v1 - gap)) / norm - stroke * 0.35, outside)
        ink1 = np.maximum(_cov(d1, texel), 0.8 * _cov(d2, texel))
        if int(c.get("chevronLines", 2)) >= 3:
            d3 = np.maximum(np.abs(v - (v1 - 2.0 * gap)) / norm - stroke / 2.0, outside)
            ink1 = np.maximum(ink1, 0.9 * _cov(d3, texel))
    elif pat == "dots":
        c = r["dots"]
        pdx = rw / float(c["dotsPerRowPerRoll"])
        pdy = rw / float(c["rowsPerRoll"])
        xs, yd = xr - mrx, ys - mry
        row = np.round(yd / pdy).astype(int)
        dy = yd - row * pdy
        x2 = xs - (row & 1) * pdx / 2.0
        ddx = x2 - np.round(x2 / pdx) * pdx
        rd = float(c["dotHalfDiagM"])
        ink1 = _cov((np.abs(ddx) + np.abs(dy) - rd) / math.sqrt(2.0), texel)
        outer = _cov((np.abs(ddx) + np.abs(dy) - rd - float(c["haloM"])) / math.sqrt(2.0), texel)
        ink2 = np.clip(outer - ink1, 0.0, 1.0)
    else:
        raise ValueError("unknown wallpaper pattern %r (chevron | dots)" % pat)

    # printed ink density: fine noise, a little uneven like a real print
    dn = float(r["print"]["densityNoise"])
    dens = 1.0 + dn * np.clip(_unit_noise(n, 1.0, rng), -2.5, 2.5)
    ink1 = np.clip(ink1 * dens, 0.0, 1.0)
    ink3 = np.clip(ink3 * dens, 0.0, 1.0)

    # seams
    s = r["seams"]
    gap = _cov(np.abs(dx) - float(s["gapWidthM"]) / 2.0, texel)
    lift_seg = _smoothstep(1.0 - float(s["liftShare"]) - 0.1, 1.0 - float(s["liftShare"]) + 0.1, seg)
    L = 0.15 + 0.85 * lift_seg
    right = (dx >= 0).astype(float)
    liftw, lifth = float(s["liftWidthM"]), float(s["liftHeightM"])
    h_lift = right * L * lifth * (1.0 - np.clip(dx / liftw, 0.0, 1.0)) ** 2
    shadow = (1.0 - right) * L * np.clip(1.0 - np.abs(dx) / float(s["shadowWidthM"]), 0.0, 1.0) ** 1.5
    pale = right * (0.3 + 0.7 * L) * _cov(dx - float(s["paleEdgeM"]) - float(s["gapWidthM"]) / 2.0, texel) * (dx > float(s["gapWidthM"]) / 2.0)
    dirt = np.exp(-((dx / (float(s["dirtBandM"]) / 2.0)) ** 2)) * (0.35 + 0.65 * seg2)

    # emboss, paper grain
    e = r["emboss"]
    emb = 0.6 * _unit_noise(n, float(e["cellM"]) / texel / 2.5, rng) + 0.4 * _unit_noise(n, float(e["grainCellM"]) / texel / 2.5, rng)
    emb = np.clip(emb, -3.0, 3.0)
    grain = np.clip(_unit_noise(n, 0.8, rng), -3.0, 3.0)
    height = float(e["amplitudeM"]) * emb + h_lift - float(s["gapDepthM"]) * gap

    # yellowing field (uneven; position-dependent gradients are an engine layer, a tile repeats)
    yl = r["yellowing"]
    yel = 0.6 * periodic_noise((n, n), float(yl["cellM"]) / texel / 2.5, int(r["seed"]) + 11) + 0.4 * periodic_noise(
        (n, n), float(yl["fineCellM"]) / texel / 2.5, int(r["seed"]) + 12
    )

    ro = r["roughness"]
    rough = (
        float(ro["base"])
        + float(ro["ink"]) * np.clip(ink1 + ink3, 0.0, 1.0)
        + float(ro["grain"]) * grain / 3.0
        + float(ro["dirt"]) * dirt
        + float(ro["gap"]) * gap
        + float(ro["shadow"]) * shadow
    )
    hn = (height - float(r["heightMinM"])) / float(r["heightRangeM"])
    normal = _normal_from_height(height, texel, float(r["normalStrength"]))
    return {
        "texelM": texel,
        "sizeM": size,
        "height": np.clip(hn, 0.0, 1.0),
        "heightM": height,
        "normal": normal,
        "rough": np.clip(rough, 0.05, 1.0),
        "metal": np.zeros((n, n)),
        "ink": np.stack([ink1, ink2, ink3], axis=-1),
        "seam": np.stack([gap, shadow, np.clip(dirt, 0.0, 1.0), pale], axis=-1),
        "tone": np.stack([0.5 + 0.5 * rtone[roll], yel, np.clip(0.5 + grain / 6.0, 0.0, 1.0)], axis=-1),
        "stats": {
            "inkCoverage": round(float((ink1 > 0.5).mean()), 4),
            "stripeCoverage": round(float((ink2 > 0.5).mean()), 4),
            "rolls": rolls,
            "dropMatchM": [round(float(v), 5) for v in drop],
            "rollTone": [round(float(v), 3) for v in rtone],
            "liftedShare": round(float((lift_seg > 0.5).mean()), 3),
        },
    }


def wallpaper_colour(maps, pal):
    """Linear colour (h, w, 3) of a wallpaper tile from its masks and a palette."""
    P = dict(WALLPAPER_PALETTE, **pal)
    ink, seam, tone = maps["ink"], maps["seam"], maps["tone"]
    col = parse_colour(P["ground"])[None, None, :] * np.ones_like(ink[..., :3])
    fade = 1.0 - float(P["printFade"]) * tone[..., 1]  # the print fades where the age field is high (UV, light)
    for chan, key, op in ((1, "stripe", "stripeOpacity"), (0, "chevron", "chevronOpacity"), (2, "dash", "dashOpacity")):
        a = (ink[..., chan] * float(P[op]) * fade)[..., None]
        col = col * (1.0 - a) + parse_colour(P[key])[None, None, :] * a
    rtone = (tone[..., 0] - 0.5) * 2.0
    yel = (tone[..., 1] - 0.5) * 2.0
    grain = (tone[..., 2] - 0.5) * 6.0
    col = col * (1.0 + float(P["rollToneAmp"]) * rtone + float(P["yellowAmp"]) * yel + float(P["grainAmp"]) * grain / 3.0)[..., None]
    col[..., 2] *= 1.0 - float(P["yellowBlue"]) * yel  # yellower where the field is high: blue drops
    col = col * (1.0 - float(P["dirtDark"]) * seam[..., 2] - float(P["shadowDark"]) * seam[..., 1])[..., None]
    col[..., 2] *= 1.0 - float(P["dirtYellow"]) * seam[..., 2]  # paste and smoke stain: the seam band yellows
    pe = (seam[..., 3] * float(P["paleEdgeOpacity"]))[..., None]
    col = col * (1.0 - pe) + parse_colour(P["paleEdge"])[None, None, :] * pe
    g = (seam[..., 0] * float(P["gapOpacity"]))[..., None]
    col = col * (1.0 - g) + parse_colour(P["gapColour"])[None, None, :] * g
    return _target(np.maximum(col, 0.0), P)


# ---- ceiling tile -------------------------------------------------------------------------------------
def _draw_worms(n, texel, f, rng, bounds, keep):
    """Fissures as bent, tapered worms (a three-segment random walk) into a depth map (0..1, max-combined)
    inside ``bounds`` (m: x0, x1, y0, y1). Lengths are skewed short (``u ** 2.5``), width grows with
    length; widths below one texel are drawn at one texel with their depth scaled (they would alias
    otherwise). Returns ``(depth01, count)``."""
    depth = np.zeros((n, n), dtype=np.float32)
    l_lo, l_hi = f["lengthM"]
    w_lo, w_hi = f["widthM"]
    d_lo, d_hi = f["depthM"]
    x0, x1, y0, y1 = bounds
    target = float(f["coverage"]) * (x1 - x0) * (y1 - y0) * 1.2
    acc, count = 0.0, 0
    bend = math.radians(float(f["bendDeg"]))
    dmax = float(d_hi)
    while acc < target:
        L = l_lo + (l_hi - l_lo) * rng.uniform() ** 2.5
        t = (L - l_lo) / max(l_hi - l_lo, 1e-9)
        w = float(np.clip(w_lo + (w_hi - w_lo) * (0.3 + 0.6 * t) * rng.uniform(0.7, 1.2), w_lo, w_hi))
        cx, cy = rng.uniform(x0, x1), rng.uniform(y0, y1)
        th = rng.uniform(0.0, math.pi)
        pts = [(0.0, 0.0)]
        for _ in range(3):
            th += rng.uniform(-bend, bend)
            pts.append((pts[-1][0] + L / 3.0 * math.cos(th), pts[-1][1] + L / 3.0 * math.sin(th)))
        mx = sum(p[0] for p in pts) / 4.0
        my = sum(p[1] for p in pts) / 4.0
        pts = [(cx + p[0] - mx, cy + p[1] - my) for p in pts]
        r_eff = max(w / 2.0, 0.7 * texel)
        d_i = rng.uniform(d_lo, d_hi) * min(1.0, (w / 2.0) / (0.7 * texel)) / dmax
        pad = r_eff + 2.0 * texel
        xs_, ys_ = [p[0] for p in pts], [p[1] for p in pts]
        i0, i1 = int((min(xs_) - pad) / texel), int((max(xs_) + pad) / texel) + 1
        j0, j1 = int((min(ys_) - pad) / texel), int((max(ys_) + pad) / texel) + 1
        i0, j0, i1, j1 = max(i0, 0), max(j0, 0), min(i1, n), min(j1, n)
        if i1 <= i0 or j1 <= j0:
            continue
        px = (np.arange(i0, i1) + 0.5) * texel
        py = (np.arange(j0, j1) + 0.5) * texel
        PX, PY = np.meshgrid(px, py)
        prof = np.zeros(PX.shape)
        for k in range(3):
            (sx, sy), (ex, ey) = pts[k], pts[k + 1]
            vx, vy = ex - sx, ey - sy
            ll = vx * vx + vy * vy + 1e-18
            tt = np.clip(((PX - sx) * vx + (PY - sy) * vy) / ll, 0.0, 1.0)
            dd = np.hypot(PX - (sx + tt * vx), PY - (sy + tt * vy))
            taper = 0.4 + 0.6 * np.sin(np.pi * (k + tt) / 3.0)
            prof = np.maximum(prof, np.clip(1.0 - (dd / (r_eff * taper)) ** 2, 0.0, 1.0))
        win = depth[j0:j1, i0:i1]
        np.maximum(win, (prof * d_i).astype(np.float32), out=win)
        acc += L * w * 0.8
        count += 1
    return depth.astype(np.float64), count


def ceiling_tile(r, n):
    """Maps of one ceiling module: acoustic tile with half a T-bar on every edge (and an optional vent)."""
    rng = np.random.default_rng(int(r["seed"]))
    W = float(r["moduleM"])
    texel = W / n
    x, y = _grid(n, texel)
    hw = float(r["gridFaceM"]) / 2.0
    dxe = np.minimum(x, W - x)
    dye = np.minimum(y, W - y)
    d = np.minimum(dxe, dye)  # distance to the nearest tee centre line
    grid = _cov(d - hw, texel)
    e = hw - d
    radius = float(r["gridEdgeRadiusM"])
    q = np.clip(e / radius, 0.0, 1.0)
    rounded = np.sqrt(np.clip(1.0 - (1.0 - q) ** 2, 0.0, 1.0))
    proud = float(r["gridProudM"])
    h_grid = proud * rounded

    # vent (optional): square louvred grille centred in the tile
    v = r["vent"]
    vent_on = bool(v["enabled"])
    vent_slot = vent_frame = vent_slat = np.zeros((n, n))
    vent_outer = np.zeros((n, n))
    if vent_on:
        hv = float(v["sizeM"]) / 2.0
        fr = float(v["frameM"])
        cx = cy = W / 2.0
        sq = np.maximum(np.abs(x - cx), np.abs(y - cy))
        vent_outer = _cov(sq - hv, texel)
        inner = _cov(sq - (hv - fr), texel)
        vent_frame = np.clip(vent_outer - inner, 0.0, 1.0)
        m = (y - (cy - hv + fr)) % float(v["pitchM"])
        slot_w = float(v["slotM"])
        slot = _cov(np.abs(m - slot_w / 2.0) - slot_w / 2.0, texel)
        vent_slot = slot * inner
        vent_slat = inner * (1.0 - slot)

    # fissures and pinholes only on the open tile face, away from the tee and the vent
    margin = hw + float(r["contactShadowM"]) + 0.0015
    D, nworm = _draw_worms(n, texel, r["fissure"], rng, (margin, W - margin, margin, W - margin), None)
    ph = r["pinholes"]
    n_pin = int(round(float(ph["perCm2"]) * ((W - 2 * margin) * 100.0) ** 2))
    pin = np.zeros((n, n))
    dlo, dhi = ph["diameterM"]
    for _ in range(n_pin):
        px, py = rng.uniform(margin, W - margin), rng.uniform(margin, W - margin)
        rad = rng.uniform(float(dlo), float(dhi)) / 2.0
        i0, i1 = int((px - rad) / texel) - 1, int((px + rad) / texel) + 3
        j0, j1 = int((py - rad) / texel) - 1, int((py + rad) / texel) + 3
        xs = (np.arange(i0, i1) + 0.5) * texel
        ys = (np.arange(j0, j1) + 0.5) * texel
        XX, YY = np.meshgrid(xs, ys)
        c = _cov(np.hypot(XX - px, YY - py) - rad, texel)
        win = pin[j0:j1, i0:i1]
        np.maximum(win, c, out=win)
    open_face = (1.0 - grid) * (1.0 - vent_outer)
    D = D * open_face
    pin = pin * open_face

    gr = r["grain"]
    gz = np.clip(_unit_noise(n, float(gr["cellM"]) / texel / 2.5, rng), -3.0, 3.0)
    mot = 0.6 * periodic_noise((n, n), float(r["mottle"]["cellM"]) / texel / 2.5, int(r["seed"]) + 21) + 0.4 * periodic_noise(
        (n, n), float(r["mottle"]["fineCellM"]) / texel / 2.5, int(r["seed"]) + 22
    )
    contact = np.exp(-np.maximum(d - hw, 0.0) / float(r["contactShadowM"])) * (1.0 - grid) * (1.0 - vent_outer)
    reveal = np.clip(1.0 - (d - hw) / float(r["revealM"]), 0.0, 1.0) * (1.0 - grid)

    dmax = float(r["fissure"]["depthM"][1])
    h_tile = -D * dmax - float(ph["depthM"]) * pin + float(gr["heightM"]) * gz - float(r["revealDropM"]) * reveal
    if vent_on:
        h_tile = (
            h_tile * (1.0 - vent_outer)
            + vent_outer * (vent_frame * proud * 0.9 - vent_slat * float(v["slatDepthM"]) - vent_slot * float(v["slotDepthM"]))
        )
    height = h_tile * (1.0 - grid) + h_grid * grid
    ro = r["roughness"]
    tile_rough = float(ro["tile"]) + float(ro["grain"]) * gz / 3.0 + float(ro["fissure"]) * D
    rough = tile_rough * (1.0 - grid) + float(ro["grid"]) * grid
    if vent_on:
        rough = rough * (1.0 - vent_outer) + vent_outer * (
            float(ro["frame"]) * vent_frame + float(ro["slat"]) * vent_slat + 0.9 * vent_slot
        )
    cav = np.clip(np.maximum(D, 0.8 * pin), 0.0, 1.0)
    hn = (height - float(r["heightMinM"])) / float(r["heightRangeM"])
    normal = _normal_from_height(height, texel, float(r["normalStrength"]))
    return {
        "texelM": texel,
        "sizeM": W,
        "height": np.clip(hn, 0.0, 1.0),
        "heightM": height,
        "normal": normal,
        "rough": np.clip(rough, 0.05, 1.0),
        "metal": np.zeros((n, n)),
        "mask": np.stack([cav, grid, np.clip(contact + reveal * 0.5, 0.0, 1.0), vent_slot], axis=-1),
        "tone": np.stack([mot, np.clip(0.5 + gz / 6.0, 0.0, 1.0), vent_frame], axis=-1),
        "stats": {
            "fissureCount": nworm,
            "fissureCoverage": round(float((D > 0.25).mean() / max(float(open_face.mean()), 1e-9)), 4),
            "fissureCoverageOfTotal": round(float((D > 0.25).mean()), 4),
            "pinholeCount": n_pin,
            "pinholeDensityPerCm2": round(n_pin / (((W - 2 * margin) * 100.0) ** 2), 3),
            "gridFacePx": round(float(r["gridFaceM"]) / texel, 1),
            "vent": vent_on,
        },
    }


def ceiling_colour(maps, pal, heightM=None, proud=0.0007):
    P = dict(CEILING_PALETTE, **pal)
    mask, tone = maps["mask"], maps["tone"]
    cav, grid, contact, slot = (mask[..., i] for i in range(4))
    frame = tone[..., 2]
    col = parse_colour(P["tile"])[None, None, :] * np.ones_like(mask[..., :3])
    mot = (tone[..., 0] - 0.5) * 2.0
    grain = (tone[..., 1] - 0.5) * 6.0
    col = col * (1.0 + float(P["mottleAmp"]) * mot + float(P["grainAmp"]) * grain / 3.0)[..., None]
    col = col * (1.0 - float(P["fissureDark"]) * cav - float(P["contactDark"]) * contact)[..., None]
    fr = frame[..., None]
    col = col * (1.0 - fr) + parse_colour(P["frame"])[None, None, :] * fr
    # louvre slats are the vent interior that is neither slot nor frame: marked by slot / frame masks only,
    # so interior pixels with frame = 0 and slot < 1 inside the vent take the slat colour via the vent mask
    if maps.get("vent_inner") is not None:
        vi = np.clip(maps["vent_inner"] * (1.0 - slot), 0.0, 1.0)[..., None]
        col = col * (1.0 - vi) + parse_colour(P["slat"])[None, None, :] * vi
    s = slot[..., None]
    col = col * (1.0 - s) + parse_colour(P["slot"])[None, None, :] * s
    g = grid[..., None]
    gcol = parse_colour(P["grid"])[None, None, :] * np.ones_like(col)
    if heightM is not None:
        shade = np.clip(heightM / proud, 0.0, 1.0)
        gcol = gcol * (1.0 - float(P["gridEdgeDark"]) * (1.0 - shade))[..., None]
    col = col * (1.0 - g) + gcol * g
    return _target(np.maximum(col, 0.0), P)


def _target(col, P):
    if P.get("targetY"):
        col = col * (float(P["targetY"]) / max(float(luma(col).mean()), 1e-9))
    return col


KINDS = {"wallpaper": (wallpaper, WALLPAPER_DEFAULTS), "ceiling_tile": (ceiling_tile, CEILING_DEFAULTS)}

_MASK_FILES = {
    "wallpaper": {"ink": 3, "seam": 4, "tone": 3},
    "ceiling_tile": {"mask": 4, "tone": 3},
}


# ---- files --------------------------------------------------------------------------------------------
def _path(out_dir, stem, name):
    return os.path.join(out_dir, "%s_%s.png" % (stem, name))


def load_manifest(out_dir):
    with open(os.path.join(out_dir, "manifest.json")) as fh:
        return json.load(fh)


def _load(out_dir, man, name):
    arr, _ = pngio.read_png(_path(out_dir, man["stem"], name))
    return arr


def build(recipe_path, out_dir, res=None, stem=None, seed=None, overrides=None):
    """Recipe file (or dict) -> structure maps in ``out_dir``. Returns the manifest."""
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
    walked, used = resolve_refs(recipe, base)
    kind = walked.get("kind")
    if kind not in KINDS:
        raise ValueError("unknown kind %r; known: %s" % (kind, ", ".join(sorted(KINDS))))
    fn, defaults = KINDS[kind]
    r = _merge(defaults, {k: v for k, v in walked.items() if k not in ("specFile", "stem")})
    if res is not None:
        r["res"] = int(res)
    n = int(r["res"])
    stem = stem or recipe.get("stem") or kind
    out_dir = os.path.abspath(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    maps = fn(r, n)
    hashes = {}
    hashes["height"] = pngio.write_png(_path(out_dir, stem, "height"), maps["height"], bits=16)
    hashes["normal"] = pngio.write_png(_path(out_dir, stem, "normal"), maps["normal"], bits=8)
    hashes["rough"] = pngio.write_png(_path(out_dir, stem, "rough"), maps["rough"], bits=8)
    hashes["metal"] = pngio.write_png(_path(out_dir, stem, "metal"), maps["metal"], bits=8)
    for name in _MASK_FILES[kind]:
        hashes[name] = pngio.write_png(_path(out_dir, stem, name), maps[name], bits=16)
    h = maps["heightM"]
    rough = maps["rough"]
    normal = maps["normal"]
    man = {
        "kit": kit_info(),
        "kind": kind,
        "stem": stem,
        "res": n,
        "patchSizeM": maps["sizeM"],
        "texelM": maps["texelM"],
        "pixelsPerMetre": round(1.0 / maps["texelM"], 1),
        "heightMinM": float(r["heightMinM"]),
        "heightRangeM": float(r["heightRangeM"]),
        "heightMeasuredM": [round(float(h.min()), 6), round(float(h.max()), 6)],
        "normalStrength": float(r["normalStrength"]),
        "roughnessMean": round(float(rough.mean()), 4),
        "roughnessStd": round(float(rough.std()), 4),
        "normalMean": [round(float(v), 4) for v in normal.mean(axis=(0, 1))],
        "stats": maps["stats"],
        "recipe": r,
        "resolved": used,
        "maps": hashes,
    }
    with open(os.path.join(out_dir, "manifest.json"), "w") as fh:
        json.dump(man, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return man


def colorize(out_dir, palette, overrides=None, stem=None):
    """Colour the structure maps with ``palette`` (dict or JSON path); writes ``<stem>_color.png`` and
    ``colour.json``. Structure maps are only read. Returns the colour record."""
    base = "."
    if isinstance(palette, str):
        base = os.path.dirname(os.path.abspath(palette))
        with open(palette) as fh:
            palette = json.load(fh)
    palette, used = resolve_refs(palette, base)
    man = load_manifest(out_dir)
    if stem:
        man = dict(man, stem=stem)
    kind = man["kind"]
    pal = {k: v for k, v in palette.items() if k != "specFile"}
    pal.update(overrides or {})
    maps = {name: _load(out_dir, man, name) for name in _MASK_FILES[kind]}
    if kind == "wallpaper":
        lin = wallpaper_colour(maps, pal)
        defaults = WALLPAPER_PALETTE
    else:
        hn = _load(out_dir, man, "height")[..., 0]
        hm = hn * float(man["heightRangeM"]) + float(man["heightMinM"])
        vent = man["recipe"]["vent"]["enabled"]
        if vent:
            maps["vent_inner"] = _vent_inner(man, hm)
        lin = ceiling_colour(maps, pal, heightM=hm, proud=float(man["recipe"]["gridProudM"]))
        defaults = CEILING_PALETTE
    path = _path(out_dir, man["stem"], "color")
    digest = pngio.write_png(path, linear_to_srgb(lin), bits=8)
    rec = {
        "palette": {k: dict(defaults, **pal)[k] for k in sorted(dict(defaults, **pal))},
        "resolved": used,
        "file": os.path.basename(path),
        "sha256": digest,
        "meanLinear": [round(float(v), 5) for v in lin.mean(axis=(0, 1))],
        "meanLuminance": round(float(luma(lin).mean()), 5),
        "structureHashesUntouched": dict(man["maps"]),
    }
    with open(os.path.join(out_dir, "colour.json"), "w") as fh:
        json.dump(rec, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return rec


def _vent_inner(man, hm):
    """Interior of the vent (inside the frame) as a 0..1 mask, rebuilt from the recipe geometry."""
    r = man["recipe"]
    n = int(man["res"])
    texel = float(man["texelM"])
    W = float(r["moduleM"])
    x, y = _grid(n, texel)
    hv = float(r["vent"]["sizeM"]) / 2.0 - float(r["vent"]["frameM"])
    return _cov(np.maximum(np.abs(x - W / 2.0), np.abs(y - W / 2.0)) - hv, texel)


def tile_colour_preview(out_dir, out_path, n=2):
    """``n`` x ``n`` tiled copy of the colour map as an 8-bit PNG (numpy, no Blender)."""
    man = load_manifest(out_dir)
    arr, _ = pngio.read_png(_path(out_dir, man["stem"], "color"))
    pngio.write_png(out_path, np.tile(arr, (n, n, 1)), bits=8)
    return out_path
