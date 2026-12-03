"""Elevation from AWS Terrain Tiles (Tilezen "terrarium" PNGs), decoded with the standard library.

Each pixel stores metres as (R * 256 + G + B / 256) - 32768. Zoom 8 gives ~470 m pixels over Azerbaijan;
every STRIDE-th pixel is kept (~940 m), about 35 samples per hex.
"""

from __future__ import annotations

import math
import struct
import zlib

from ..core.source import Source, SourceInfo

ZOOM = 8
STRIDE = 2
LAT, LON = (37.6, 42.8), (43.8, 51.8)  # the map rectangle: Azerbaijan plus the margin
URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"


def tile_x(lon: float, z: int) -> int:
    return int((lon + 180) / 360 * 2 ** z)


def tile_y(lat: float, z: int) -> int:
    r = math.radians(lat)
    return int((1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * 2 ** z)


def pixel_lonlat(x: float, y: float, z: int) -> tuple[float, float]:
    """Global pixel coordinates (tile * 256 + px) → lon/lat."""
    n = 2 ** z * 256
    return x / n * 360 - 180, math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))


def decode_png(data: bytes) -> tuple[int, int, int, bytes]:
    """(width, height, channels, raw pixel bytes) of a non-interlaced 8-bit RGB/RGBA PNG."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    pos, idat = 8, []
    w = h = ch = 0
    while pos < len(data):
        n, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if kind == b"IHDR":
            w, h, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
            if depth != 8 or ctype not in (2, 6) or interlace:
                raise ValueError(f"unsupported PNG (depth {depth}, colour type {ctype}, interlace {interlace})")
            ch = 3 if ctype == 2 else 4
        elif kind == b"IDAT":
            idat.append(body)
        elif kind == b"IEND":
            break
        pos += 12 + n
    raw = zlib.decompress(b"".join(idat))
    stride = w * ch
    out = bytearray(h * stride)
    prev = bytearray(stride)
    for r in range(h):
        f = raw[r * (stride + 1)]
        line = bytearray(raw[r * (stride + 1) + 1:(r + 1) * (stride + 1)])
        for i in range(stride):
            a = line[i - ch] if i >= ch else 0
            b = prev[i]
            c = prev[i - ch] if i >= ch else 0
            if f == 1:
                line[i] = (line[i] + a) & 255
            elif f == 2:
                line[i] = (line[i] + b) & 255
            elif f == 3:
                line[i] = (line[i] + ((a + b) >> 1)) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        out[r * stride:(r + 1) * stride] = line
        prev = line
    return w, h, ch, bytes(out)


class TerrainTiles(Source):
    info = SourceInfo(
        id="terrain_tiles",
        title="Terrain Tiles (elevation)",
        publisher="Tilezen / Mapzen, on AWS Open Data",
        homepage="https://registry.opendata.aws/terrain-tiles/",
        license="Mixed open sources, attribution required: SRTM and ETOPO1 (public domain, NASA/NOAA), GMTED2010 "
        "(USGS) and others. See github.com/tilezen/joerd/blob/master/docs/attribution.md",
        description="Land elevation and Caspian depth from Tilezen's global terrain tiles at zoom 8 (~470 m pixels), "
        "every second pixel kept: about 35 samples per hex. Each hex's relief (flat, hills, mountains, peaks) comes "
        "from the mean and roughness (standard deviation) of the samples inside it.",
        used_for=["Relief (hills, mountains)", "Hill-shading", "Caspian depth"],
    )

    def _tiles(self):
        return [(x, y) for x in range(tile_x(LON[0], ZOOM), tile_x(LON[1], ZOOM) + 1)
                for y in range(tile_y(LAT[1], ZOOM), tile_y(LAT[0], ZOOM) + 1)]

    def fetch(self, force=False):
        for x, y in self._tiles():
            self.download(URL.format(z=ZOOM, x=x, y=y), f"{ZOOM}/{x}/{y}.png", force=force, expect_binary=True)

    def process(self):
        lat, lon, alt, files = [], [], [], []
        for x, y in self._tiles():
            rel = f"{ZOOM}/{x}/{y}.png"
            files.append(rel)
            w, h, ch, px = decode_png((self.raw_dir / rel).read_bytes())
            for r in range(0, h, STRIDE):
                for c in range(0, w, STRIDE):
                    lo, la = pixel_lonlat(x * 256 + c + 0.5, y * 256 + r + 0.5, ZOOM)
                    if not (LAT[0] <= la <= LAT[1] and LON[0] <= lo <= LON[1]):
                        continue
                    k = (r * w + c) * ch
                    lat.append(round(la, 4))
                    lon.append(round(lo, 4))
                    alt.append(round(px[k] * 256 + px[k + 1] + px[k + 2] / 256 - 32768))
        print(f"    {len(files)} tiles, {len(alt)} samples, altitude {min(alt)}..{max(alt)} m")
        return {"vintage": f"Tilezen terrain tiles, zoom {ZOOM}", "_files": files, "lat": lat, "lon": lon, "alt": alt}
