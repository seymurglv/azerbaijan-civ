"""ESA WorldCover 2021 land cover, read from one of the reduced-resolution overviews inside its public
Cloud-Optimized GeoTIFFs (AWS Open Data). Only the overview's tiles are downloaded (HTTP range requests),
and they are decoded with the standard library: the files are tiled, 8-bit, DEFLATE-compressed TIFFs.
"""

from __future__ import annotations

import struct
import zlib

from ..core.source import Source, SourceInfo

BASE = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map"
TILES = [(36, 42), (36, 45), (36, 48), (39, 42), (39, 45), (39, 48), (42, 42), (42, 45), (42, 48)]  # (lat, lon) of each 3° tile's SW corner
LEVEL = 5  # overview index: 36000 px / 2**5 = 1125 px per 3° (~300 m)
HEADER_BYTES = 1 << 17
# The mosaic window kept in the interim: the map rectangle (Azerbaijan plus the margin into its neighbours).
WINDOW = (43.8, 37.6, 51.0, 42.8)  # lon0, lat0, lon1, lat1

# WorldCover class → one character, so the interim stores each raster row as a short string.
LEGEND = {0: ".", 10: "t", 20: "s", 30: "g", 40: "c", 50: "b", 60: "r", 70: "i", 80: "w", 90: "f", 95: "m", 100: "l"}
CLASSES = {
    10: "Tree cover", 20: "Shrubland", 30: "Grassland", 40: "Cropland", 50: "Built-up",
    60: "Bare / sparse vegetation", 70: "Snow and ice", 80: "Permanent water bodies", 90: "Herbaceous wetland",
    95: "Mangroves", 100: "Moss and lichen",
}


def tile_name(lat: int, lon: int) -> str:
    return f"ESA_WorldCover_10m_2021_v200_N{lat:02d}E{lon:03d}_Map"


def _ifds(buf: bytes) -> list[dict]:
    """Classic or BigTIFF IFDs found in `buf` (the file's first bytes): {tag: (type, count, raw value bytes)}."""
    bo = "<" if buf[:2] == b"II" else ">"
    big = struct.unpack(bo + "H", buf[2:4])[0] == 43
    off = struct.unpack(bo + ("Q" if big else "I"), buf[8:16] if big else buf[4:8])[0]
    out = []
    while off:
        if off + 16 > len(buf):
            raise ValueError("TIFF header block too small for its IFDs; raise HEADER_BYTES")
        if big:
            n, p, esz = struct.unpack(bo + "Q", buf[off:off + 8])[0], off + 8, 20
        else:
            n, p, esz = struct.unpack(bo + "H", buf[off:off + 2])[0], off + 2, 12
        tags = {}
        for k in range(n):
            e = buf[p + k * esz:p + (k + 1) * esz]
            tag, typ = struct.unpack(bo + "HH", e[:4])
            count = struct.unpack(bo + ("Q" if big else "I"), e[4:12] if big else e[4:8])[0]
            tags[tag] = (typ, count, e[12:20] if big else e[8:12])
        out.append({"tags": tags, "bo": bo, "big": big})
        q = p + n * esz
        off = struct.unpack(bo + ("Q" if big else "I"), buf[q:q + (8 if big else 4)])[0]
    return out


def _values(buf: bytes, ifd: dict, tag: int) -> list[int]:
    typ, count, raw = ifd["tags"][tag]
    fmt = {3: "H", 4: "I", 16: "Q"}[typ]
    size = struct.calcsize(fmt)
    bo = ifd["bo"]
    if count * size <= len(raw):
        data = raw[:count * size]
    else:
        ptr = struct.unpack(bo + ("Q" if ifd["big"] else "I"), raw)[0]
        if ptr + count * size > len(buf):
            raise ValueError("TIFF tag array beyond the header block; raise HEADER_BYTES")
        data = buf[ptr:ptr + count * size]
    return list(struct.unpack(bo + fmt * count, data))


class WorldCover(Source):
    info = SourceInfo(
        id="worldcover",
        title="ESA WorldCover 2021 (v200)",
        publisher="European Space Agency (ESA WorldCover project)",
        homepage="https://esa-worldcover.org/",
        license="CC BY 4.0. © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) "
        "processed by ESA WorldCover consortium",
        description="10 m global land cover from Sentinel-1 and Sentinel-2 (2021), read at the files' built-in "
        "~300 m overview. Each hex's biome (forest, scrub, grassland, farmland, wetland, urban…) and its land-cover "
        "shares come from the pixels inside it; reservoirs and lakes come from its water class.",
        used_for=["Hex land cover (biomes)", "Forest / cropland / built-up shares", "Lakes and reservoirs"],
    )

    def _header(self, name: str, force: bool) -> bytes:
        path = self.download(f"{BASE}/{name}.tif", f"{name}/header.bin", force=force,
                             headers={"Range": f"bytes=0-{HEADER_BYTES - 1}"}, expect_binary=True)
        return path.read_bytes()

    def fetch(self, force=False):
        for lat, lon in TILES:
            name = tile_name(lat, lon)
            buf = self._header(name, force)
            ifd = _ifds(buf)[LEVEL]
            offsets, counts = _values(buf, ifd, 324), _values(buf, ifd, 325)
            for k, (o, c) in enumerate(zip(offsets, counts)):
                self.download(f"{BASE}/{name}.tif", f"{name}/L{LEVEL}_t{k}.bin", force=force,
                              headers={"Range": f"bytes={o}-{o + c - 1}"}, expect_binary=True)

    def _read_tile_image(self, name: str) -> tuple[int, bytes]:
        """(width, row-major pixel bytes) of the overview image of one 3° tile."""
        buf = (self.raw_dir / name / "header.bin").read_bytes()
        ifd = _ifds(buf)[LEVEL]
        w, h = _values(buf, ifd, 256)[0], _values(buf, ifd, 257)[0]
        tw, th = _values(buf, ifd, 322)[0], _values(buf, ifd, 323)[0]
        if _values(buf, ifd, 259)[0] not in (8, 32946) or _values(buf, ifd, 258)[0] != 8:
            raise ValueError(f"{name}: expected 8-bit DEFLATE tiles")
        across = -(-w // tw)
        img = bytearray(w * h)
        for k in range(len(_values(buf, ifd, 324))):
            tile = zlib.decompress((self.raw_dir / name / f"L{LEVEL}_t{k}.bin").read_bytes())
            tx, ty = (k % across) * tw, (k // across) * th
            for r in range(min(th, h - ty)):
                n = min(tw, w - tx)
                img[(ty + r) * w + tx:(ty + r) * w + tx + n] = tile[r * tw:r * tw + n]
        return w, bytes(img)

    def process(self):
        lon0, lat0, lon1, lat1 = WINDOW
        names, px = [], None
        images = {}
        for lat, lon in TILES:
            name = tile_name(lat, lon)
            w, img = self._read_tile_image(name)
            images[(lat, lon)] = (w, img)
            names += [f"{name}/header.bin"] + [p.relative_to(self.raw_dir).as_posix() for p in sorted((self.raw_dir / name).glob(f"L{LEVEL}_t*.bin"))]
            px = 3.0 / w
        cols, rows_n = round((lon1 - lon0) / px), round((lat1 - lat0) / px)
        rows, unknown = [], set()
        for r in range(rows_n):
            lat = lat1 - (r + 0.5) * px
            line = []
            for c in range(cols):
                lon = lon0 + (c + 0.5) * px
                key = (int(lat // 3) * 3, int(lon // 3) * 3)
                if key not in images:
                    line.append(".")
                    continue
                w, img = images[key]
                ix, iy = int((lon - key[1]) / px), int((key[0] + 3 - lat) / px)
                v = img[min(iy, w - 1) * w + min(ix, w - 1)]
                ch = LEGEND.get(v)
                if ch is None:
                    unknown.add(v)
                    ch = "."
                line.append(ch)
            rows.append("".join(line))
        if unknown:
            raise ValueError(f"WorldCover overview has non-class values {sorted(unknown)[:10]}: it was averaged, use a finer LEVEL")
        print(f"    {cols}×{rows_n} pixels of {px * 111:.2f} km (N–S)")
        return {
            "vintage": "ESA WorldCover 2021 v200",
            "_files": names,
            "lon0": lon0, "lat1": lat1, "px": px, "cols": cols,
            "legend": {ch: code for code, ch in LEGEND.items()},
            "classes": CLASSES,
            "rows": rows,
        }
