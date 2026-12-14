"""pngio: dependency-free PNG reading and writing for map data (numpy only, no bpy).

The kit's maps are data, not pictures, so they are written without any colour transform and with a
byte-exact, deterministic encoder (zlib level 6, one IDAT, no metadata): the same array always gives
the same file and the same SHA-256. 8 and 16 bits per channel; grey, RGB and RGBA.

Array convention (the kit's, Blender's): ``(h, w)`` or ``(h, w, c)`` floats 0..1 with **row 0 at the
bottom** of the picture (+Y up). The file stores the top row first, so both functions flip.

    write_png(path, arr, bits=16)
    arr, info = read_png(path)      # info = {"bits": 16, "channels": 1, "size": (w, h)}
"""

import hashlib
import struct
import zlib

import numpy as np

_SIG = b"\x89PNG\r\n\x1a\n"
_COLOUR_TYPE = {1: 0, 3: 2, 4: 6}


def _chunk(tag, data):
    body = tag + data
    return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)


def write_png(path, arr, bits=8):
    """Write ``arr`` (floats 0..1, row 0 = bottom) as an ``bits`` (8 or 16) bit PNG. Returns the
    SHA-256 of the file."""
    if bits not in (8, 16):
        raise ValueError("bits must be 8 or 16, got %r" % (bits,))
    a = np.asarray(arr, dtype=np.float64)
    if a.ndim == 2:
        a = a[:, :, None]
    h, w, c = a.shape
    if c not in _COLOUR_TYPE:
        raise ValueError("channels must be 1, 3 or 4, got %d" % c)
    top = np.clip(a[::-1], 0.0, 1.0)
    if bits == 8:
        raw = np.rint(top * 255.0).astype(np.uint8)
    else:
        raw = np.rint(top * 65535.0).astype(">u2")
    rows = np.ascontiguousarray(raw.reshape(h, w * c)).view(np.uint8).reshape(h, -1)
    scan = np.zeros((h, rows.shape[1] + 1), dtype=np.uint8)  # filter type 0 (None) on every row
    scan[:, 1:] = rows
    ihdr = struct.pack(">IIBBBBB", w, h, bits, _COLOUR_TYPE[c], 0, 0, 0)
    data = _SIG + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", zlib.compress(scan.tobytes(), 6)) + _chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(data)
    return hashlib.sha256(data).hexdigest()


def _unfilter(raw, h, stride, bpp):
    out = np.zeros((h, stride), dtype=np.uint8)
    prev = np.zeros(stride, dtype=np.uint8)
    pos = 0
    for y in range(h):
        ft = raw[pos]
        line = np.frombuffer(raw, dtype=np.uint8, count=stride, offset=pos + 1).copy()
        pos += stride + 1
        if ft == 0:
            cur = line
        elif ft == 1:  # Sub: running sum per channel lane
            cur = (np.cumsum(line.reshape(-1, bpp).astype(np.uint32), axis=0) & 0xFF).astype(np.uint8).reshape(-1)
        elif ft == 2:  # Up
            cur = (line.astype(np.uint16) + prev) .astype(np.uint8)
        elif ft in (3, 4):  # Average, Paeth: sequential in x
            cur = np.zeros(stride, dtype=np.uint8)
            for x in range(stride):
                left = int(cur[x - bpp]) if x >= bpp else 0
                up = int(prev[x])
                if ft == 3:
                    pred = (left + up) // 2
                else:
                    ul = int(prev[x - bpp]) if x >= bpp else 0
                    p = left + up - ul
                    pa, pb, pc = abs(p - left), abs(p - up), abs(p - ul)
                    pred = left if (pa <= pb and pa <= pc) else (up if pb <= pc else ul)
                cur[x] = (int(line[x]) + pred) & 0xFF
        else:
            raise ValueError("bad PNG filter type %d" % ft)
        out[y] = cur
        prev = cur
    return out


def read_png(path):
    """Read a non-interlaced grey / RGB / RGBA / grey-alpha PNG of 8 or 16 bits. Returns
    ``(arr, info)``: floats 0..1 shaped ``(h, w, c)`` (always 3-D), row 0 = bottom."""
    with open(path, "rb") as fh:
        data = fh.read()
    if data[:8] != _SIG:
        raise ValueError("%s is not a PNG" % path)
    pos, idat, ihdr = 8, [], None
    while pos < len(data):
        n, tag = struct.unpack(">I4s", data[pos : pos + 8])
        body = data[pos + 8 : pos + 8 + n]
        pos += 12 + n
        if tag == b"IHDR":
            ihdr = struct.unpack(">IIBBBBB", body)
        elif tag == b"IDAT":
            idat.append(body)
        elif tag == b"IEND":
            break
    w, h, bits, ctype, _comp, _flt, interlace = ihdr
    if interlace or bits not in (8, 16) or ctype not in (0, 2, 4, 6):
        raise ValueError("%s: unsupported PNG (bits %d, colour type %d, interlace %d)" % (path, bits, ctype, interlace))
    c = {0: 1, 2: 3, 4: 2, 6: 4}[ctype]
    bpp = c * bits // 8
    stride = w * bpp
    raw = zlib.decompress(b"".join(idat))
    lines = _unfilter(raw, h, stride, bpp)
    if bits == 8:
        a = lines.reshape(h, w, c).astype(np.float64) / 255.0
    else:
        a = lines.reshape(h, w * c * 2).view(">u2").reshape(h, w, c).astype(np.float64) / 65535.0
    return a[::-1].copy(), {"bits": bits, "channels": c, "size": (w, h)}


def sha256_file(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()
