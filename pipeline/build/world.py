"""The map itself: hex grid, land/water, relief, land cover, economic regions, rayons, rivers.

world.json calls the 14 economic regions "states" and the Rayons "counties", so the frontend's state
borders, labels and panels show the regions and its county layer shows the Rayons.

Also saves interim "_world" (grid + projection + per-cell region/rayon/water/cover) so the other
builders can drop their data onto the same hexes.

Hexes are HEX_RADIUS map units in radius (the size the frontend's art is drawn for) but only
HEX_RADIUS_KM real km: the projection is scaled by UNITS_PER_KM (see core/geo.py).
"""

from __future__ import annotations

import math
from collections import Counter

from ..core.geo import MapProjection, Shape, ShapeIndex
from ..core.hexgrid import SQRT3, HexGrid
from ..core.store import load_interim, save_interim, write_web
from .regions import REGIONS

REQUIRES = ["ssc_rayons", "natural_earth", "terrain_tiles", "worldcover"]
PRODUCES = ["_world", "world.json"]

HEX_RADIUS = 25.0  # map units
HEX_RADIUS_KM = 3.5  # real: about 6 km across, 32 km² per hex
UNITS_PER_KM = HEX_RADIUS / HEX_RADIUS_KM
MARGIN_KM = 40.0
CASPIAN_LEVEL_M = -28  # the Caspian's surface: Azerbaijan's "sea level"

# Cell owner codes (besides region index >= 0)
WATER, FOREIGN = -1, -2

LAND, OCEAN, COAST, LAKE = range(4)
COAST_DEPTH_M = -200
LAKE_MIN_PCT = 50
WATER_TABLE = [
    {"id": LAND, "name": "Land", "rule": "At least 4 of the hex's 7 sample points (centre + 6) fall on State Statistical Committee rayon or Natural Earth country outlines, and under half of its ESA WorldCover pixels are permanent water."},
    {"id": OCEAN, "name": "Sea", "color": "#1b4266", "rule": "Caspian Sea more than 200 m deep and not next to land."},
    {"id": COAST, "name": "Coast", "color": "#2d6d97", "rule": "Caspian Sea next to a land hex, or less than 200 m deep."},
    {"id": LAKE, "name": "Lake", "color": "#3a80b0", "rule": f"Most sample points on a Natural Earth lake, or at least {LAKE_MIN_PCT}% ESA WorldCover permanent water away from the Caspian (reservoirs such as Mingəçevir and Şəmkir)."},
]
WATER_NOTE = (
    "The State Statistical Committee rayon outlines and Natural Earth 1:10m country and lake outlines don't meet exactly. A sea hex "
    "above the Caspian's level becomes land when at least 4 of its 6 neighbours are land, and takes their majority "
    f"owner. Depths are measured from the Caspian's surface ({CASPIAN_LEVEL_M} m)."
)

FLAT, HILLS, MOUNTAINS, PEAKS = range(4)
HILLS_STD, MOUNTAINS_STD, MOUNTAINS_MEAN, PEAKS_MEAN = 60, 180, 2300, 2800
LAND_MIN_ALT_M = CASPIAN_LEVEL_M - 12  # samples below this inside a land hex are treated as sea floor
RELIEF_TABLE = [
    {"id": FLAT, "name": "Flat", "rule": f"Elevation standard deviation inside the hex under {HILLS_STD} m."},
    {"id": HILLS, "name": "Hills", "rule": f"Elevation standard deviation ≥ {HILLS_STD} m."},
    {"id": MOUNTAINS, "name": "Mountains", "rule": f"Elevation standard deviation ≥ {MOUNTAINS_STD} m, or mean elevation ≥ {MOUNTAINS_MEAN:,} m."},
    {"id": PEAKS, "name": "Peaks", "rule": f"Mean elevation ≥ {PEAKS_MEAN:,} m (alpine)."},
]
RELIEF_NOTE = (
    f"From terrain-tile samples (~1 km apart, about 35 per hex) with altitude ≥ {LAND_MIN_ALT_M} m, so the Caspian "
    "floor doesn't count; all samples are used if none qualify. Water hexes are always flat."
)

URBAN_MIN_PCT = 30
HIGH_BARE_M = 1500  # bare ground above this mean elevation is rock (barren), below it desert (scrub & desert)
# id, key, name, colour, WorldCover codes, rule. Ids are fixed by docs/DATA_CONTRACTS.md.
COVER = [
    (1, "forest_deciduous", "Broadleaf forest", "#4f7a35", [10], "Tree cover (10) is the largest group. Azerbaijan's forests are almost all broadleaf (beech, oak, hornbeam)."),
    (4, "scrub", "Scrub & desert", "#c9b07a", [20, 60], f"Shrubland (20) is the largest group, or bare / sparse vegetation (60) in a hex whose mean elevation is under {HIGH_BARE_M:,} m (semi-desert)."),
    (5, "grassland", "Grassland", "#a9b35a", [30, 100], "Grassland (30) plus moss and lichen (100: alpine meadows) is the largest group."),
    (7, "cropland", "Cropland", "#c2b84e", [40], "Cropland (40) is the largest group."),
    (8, "wetland", "Wetland", "#4f8a6e", [90, 95], "Herbaceous wetland (90) is the largest group."),
    (9, "urban", "Urban", "#8a8378", [50], f"Built-up (50) is ≥ {URBAN_MIN_PCT}% of the hex's land, whatever else is there."),
    (10, "barren", "Barren", "#bfae95", [60], f"Bare / sparse vegetation (60) is the largest group and the hex's mean elevation is {HIGH_BARE_M:,} m or more (rock, scree)."),
    (11, "ice", "Ice & snow", "#e8eef2", [70], "Snow and ice (70) is the largest group."),
]
COVER_NOTE = (
    "From ESA WorldCover 2021 (~300 m overview), sampled on a 0.35 km lattice inside each land hex (about 260 points). "
    "Permanent water (80) and no-data pixels are ignored; shares are of the remaining land points, rounded to whole "
    "percent, and the urban threshold is applied to the rounded built-up share. WorldCover has no separate pasture "
    "class: pasture is counted as grassland."
)
GROUPS = {"forest": (10,), "scrub": (20,), "grassland": (30, 100), "cropland": (40,), "wetland": (90, 95), "bare": (60,), "ice": (70,)}
GROUP_ID = {"forest": 1, "scrub": 4, "grassland": 5, "cropland": 7, "wetland": 8, "ice": 11}
URBAN_ID, SCRUB_ID, BARREN_ID = 9, 4, 10
PCT = {
    "forest": (10,), "crop": (40,), "pasture": (), "grass": (30, 100), "shrub": (20, 60),
    "wetland": (90, 95), "developed": (50,),
}
COVER_STEP_KM = 0.35


def classify_relief(mean: float, std: float) -> int:
    if mean >= PEAKS_MEAN:
        return PEAKS
    if std >= MOUNTAINS_STD or mean >= MOUNTAINS_MEAN:
        return MOUNTAINS
    if std >= HILLS_STD:
        return HILLS
    return FLAT


def is_valley_floor(samples: list) -> bool:
    """True when the lower 60% of a hex's land samples is flat lowland (within 60 m, under 400 m)."""
    if len(samples) < 6:
        return False
    v = sorted(samples)
    lo = v[: max(3, int(len(v) * 0.6))]
    return lo[-1] < 400 and lo[-1] - lo[0] < 60


def dominant_cover(counts: Counter, land: int, mean_elev: float) -> int:
    """Cover id for a hex from its WorldCover class counts (land = points that are not water or no-data)."""
    if not land:
        return 0
    if round(100 * counts[50] / land) >= URBAN_MIN_PCT:
        return URBAN_ID
    best, best_n = None, 0
    for g, codes in GROUPS.items():  # dict order breaks ties
        n = sum(counts[c] for c in codes)
        if n > best_n:
            best, best_n = g, n
    if best is None:
        return 0  # only built-up land below the urban threshold
    if best == "bare":
        return BARREN_ID if mean_elev >= HIGH_BARE_M else SCRUB_ID
    return GROUP_ID[best]


def simplify(points, min_d):
    out = [points[0]]
    for p in points[1:-1]:
        if math.dist(p, out[-1]) >= min_d:
            out.append(p)
    out.append(points[-1])
    return out


def clip_segment(p, q, w, h):
    """Liang–Barsky: the part of segment p→q inside [0,w]×[0,h], or None."""
    (x0, y0), (x1, y1) = p, q
    dx, dy = x1 - x0, y1 - y0
    t0, t1 = 0.0, 1.0
    for pk, qk in ((-dx, x0), (dx, w - x0), (-dy, y0), (dy, h - y0)):
        if pk == 0:
            if qk < 0:
                return None
            continue
        t = qk / pk
        if pk < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return None
    return (x0 + t0 * dx, y0 + t0 * dy), (x0 + t1 * dx, y0 + t1 * dy)


def clip_polyline(pts, w, h):
    """Split a polyline into the pieces that lie inside the map rectangle."""
    pieces, cur = [], []
    for p, q in zip(pts, pts[1:]):
        seg = clip_segment(p, q, w, h)
        if seg is None:
            if len(cur) >= 2:
                pieces.append(cur)
            cur = []
            continue
        a, b = seg
        if cur and math.dist(cur[-1], a) < 1e-9:
            cur.append(b)
        else:
            if len(cur) >= 2:
                pieces.append(cur)
            cur = [a, b]
        if b != q:
            pieces.append(cur)
            cur = []
    if len(cur) >= 2:
        pieces.append(cur)
    return pieces


def land_runs(pts, is_land, step):
    """Split a projected polyline (densified every `step` units) into the runs whose points satisfy is_land."""
    runs, cur = [], []
    for k, (p, q) in enumerate(zip(pts, pts[1:])):
        n = max(1, math.ceil(math.dist(p, q) / step))
        for j in range(0 if k == 0 else 1, n + 1):
            t = j / n
            pt = (p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1]))
            if is_land(pt):
                cur.append(pt)
            else:
                if len(cur) >= 2:
                    runs.append(cur)
                cur = []
    if len(cur) >= 2:
        runs.append(cur)
    return runs


def join_lines(lines, tol):
    """Greedily join polylines whose ends meet (within `tol`), reversing pieces as needed."""
    lines = [list(l) for l in lines]
    joined = True
    while joined:
        joined = False
        for a in range(len(lines)):
            for b in range(len(lines)):
                if a == b or not lines[a] or not lines[b]:
                    continue
                la, lb = lines[a], lines[b]
                for la2, lb2 in ((la, lb), (la, lb[::-1]), (la[::-1], lb), (la[::-1], lb[::-1])):
                    if math.dist(la2[-1], lb2[0]) <= tol:
                        lines[a] = la2 + lb2[1:]
                        lines[b] = []
                        joined = True
                        break
        lines = [l for l in lines if l]
    return lines


def hex_lattice(radius: float, step: float) -> list[tuple[float, float]]:
    """Offsets of a square lattice (spacing `step`) that fall inside a pointy-top hex."""
    half_w = SQRT3 / 2 * radius
    n = int(radius // step) + 1
    out = []
    for iy in range(-n, n + 1):
        for ix in range(-n, n + 1):
            x, y = (ix + 0.5) * step, (iy + 0.5) * step
            if abs(x) <= half_w and abs(y) <= radius - abs(x) / SQRT3:
                out.append((x, y))
    return out


def majority(values: list, centre) -> object:
    """Most common value; ties go to `centre` if it is among the tied, else to the first seen."""
    counts = Counter(values)
    top = max(counts.values())
    tied = [v for v in counts if counts[v] == top]
    return centre if centre in tied else tied[0]


def rayon_table(ssc_rayons: list[dict]) -> tuple[list[dict], list[dict]]:
    """(regions, rayons) in REGIONS order; each rayon has its region index and its official outline rings.
    Every Rayon must be on the committee's map, in the economic region ("zone") REGIONS puts it in."""
    by_name = {r["name"]: r for r in ssc_rayons}
    regions, rayons = [], []
    for k, (abbr, name, name_en, zone, members) in enumerate(REGIONS):
        regions.append({"fips": f"{k + 1:02d}", "abbr": abbr, "name": name, "name_en": name_en})
        for rid, rname in members:
            r = by_name.pop(rname, None)
            if r is None:
                raise ValueError(f"the State Statistical Committee map has no {rname!r}")
            if r["zone"] != zone:
                raise ValueError(f"{rname} is in zone {r['zone']} on the committee's map, not {name} ({zone})")
            rayons.append({"id": rid, "name": rname, "region": k, "rings": r["rings"]})
    if by_name:
        raise ValueError(f"units on the committee's map but not in REGIONS: {sorted(by_name)}")
    return regions, rayons


def build() -> None:
    ne = load_interim("natural_earth")
    dem = load_interim("terrain_tiles")
    wc = load_interim("worldcover")
    regions, rayons = rayon_table(load_interim("ssc_rayons")["rayons"])

    # Projection: fit Azerbaijan with a margin.
    probe = MapProjection(0, 0, 0, UNITS_PER_KM)
    xs, ys = [], []
    for r in rayons:
        for ring in r["rings"]:
            for lon, lat in ring:
                x, y = probe._albers(lon, lat)
                xs.append(x * UNITS_PER_KM)
                ys.append(y * UNITS_PER_KM)
    margin = MARGIN_KM * UNITS_PER_KM
    proj = MapProjection(min(xs), max(ys), margin, UNITS_PER_KM)
    width = max(xs) - min(xs) + 2 * margin
    height = max(ys) - min(ys) + 2 * margin
    grid = HexGrid.covering(width, height, HEX_RADIUS)
    print(f"    grid {grid.cols}×{grid.rows} = {grid.size} hexes of {HEX_RADIUS_KM:g} km radius")

    def shape(rings):
        return Shape([[proj(lon, lat) for lon, lat in r] for r in rings])

    cell_units = 8 * HEX_RADIUS
    rayon_idx = ShapeIndex([shape(r["rings"]) for r in rayons], cell_km=cell_units)
    foreign_idx = ShapeIndex([shape(c["rings"]) for c in ne["countries"]], cell_km=cell_units)
    lake_idx = ShapeIndex([shape(l["rings"]) for l in ne["lakes"]], cell_km=cell_units)

    # --- elevation statistics per hex (land samples and all samples) -----------------------------
    stats_all = [[0, 0.0, 0.0] for _ in range(grid.size)]
    stats_land = [[0, 0.0, 0.0] for _ in range(grid.size)]
    samples_land = [[] for _ in range(grid.size)]
    below_sea = [0] * grid.size  # samples below the Caspian's surface ...
    below_sum = [0.0] * grid.size  # ... and their depth sum (m below the surface)
    for lat, lon, alt in zip(dem["lat"], dem["lon"], dem["alt"]):
        i = grid.cell_at(*proj(lon, lat))
        if i < 0:
            continue
        if alt < CASPIAN_LEVEL_M:
            below_sea[i] += 1
            below_sum[i] += alt - CASPIAN_LEVEL_M
        for st in (stats_all[i], stats_land[i]) if alt >= LAND_MIN_ALT_M else (stats_all[i],):
            st[0] += 1
            st[1] += alt
            st[2] += alt * alt
        if alt >= LAND_MIN_ALT_M:
            samples_land[i].append(alt)

    def mean_std(st):
        n, s1, s2 = st
        if not n:
            return None, None
        m = s1 / n
        return m, math.sqrt(max(0.0, s2 / n - m * m))

    # --- ownership: majority of 7 sample points --------------------------------------------------
    offsets = [(0.0, 0.0)] + [
        (0.6 * HEX_RADIUS * math.cos(math.radians(60 * k - 30)), 0.6 * HEX_RADIUS * math.sin(math.radians(60 * k - 30)))
        for k in range(6)
    ]
    owner = [WATER] * grid.size
    water = [OCEAN] * grid.size
    county = [-1] * grid.size  # rayon index
    county_samples: list[list[int]] = [[] for _ in range(grid.size)]
    for i in range(grid.size):
        cx, cy = grid.center(*grid.col_row(i))
        kinds = []
        for dx, dy in offsets:
            x, y = cx + dx, cy + dy
            if lake_idx.locate(x, y) >= 0:
                kinds.append("lake")
            elif (r := rayon_idx.locate(x, y)) >= 0:
                kinds.append(r)
            elif foreign_idx.locate(x, y) >= 0:
                kinds.append(FOREIGN)
            else:
                kinds.append("sea")
        land = [k for k in kinds if not isinstance(k, str)]
        if len(land) * 2 > len(kinds):
            az = [k for k in land if k >= 0]
            n_foreign = len(land) - len(az)
            if len(az) > n_foreign or (len(az) == n_foreign and kinds[0] != FOREIGN):
                county[i] = majority(az, kinds[0])
                owner[i] = rayons[county[i]]["region"]
                county_samples[i] = [k if not isinstance(k, str) and k >= 0 else -1 for k in kinds]
            else:
                owner[i] = FOREIGN
            water[i] = LAND
        else:
            wet = [k for k in kinds if isinstance(k, str)]
            water[i] = LAKE if wet.count("lake") > wet.count("sea") else OCEAN

    # Sliver fix: outline gaps leave water hexes on land. A sea hex above the Caspian's level with at
    # least 4 land neighbours becomes land and takes its land neighbours' majority owner (and rayon).
    slivers = []
    for i in range(grid.size):
        if water[i] != OCEAN:
            continue
        m, _ = mean_std(stats_all[i])
        nb = [j for j in grid.neighbours(i) if water[j] == LAND]
        if m is not None and m > CASPIAN_LEVEL_M + 1 and len(nb) >= 4:
            slivers.append((i, Counter(owner[j] for j in nb).most_common(1)[0][0], Counter(county[j] for j in nb).most_common(1)[0][0]))
    for i, o, c in slivers:
        owner[i], water[i], county[i] = o, LAND, c if o >= 0 else -1
        if o >= 0:
            county_samples[i] = [c] * 7
    print(f"    {len(slivers)} sliver water hexes turned into land")

    # --- land cover from WorldCover (also turns reservoirs into lakes) ----------------------------
    lattice = hex_lattice(HEX_RADIUS, COVER_STEP_KM * UNITS_PER_KM)
    rows, legend, px, lon0, lat1, ncols = wc["rows"], wc["legend"], wc["px"], wc["lon0"], wc["lat1"], wc["cols"]
    nrows = len(rows)
    cover = [0] * grid.size
    pct = {k: [0] * grid.size for k in PCT}
    lakes_from_cover = 0
    for i in range(grid.size):
        if water[i] != LAND:
            continue
        cx, cy = grid.center(*grid.col_row(i))
        counts: Counter = Counter()
        for ox, oy in lattice:
            lon, lat = proj.inverse(cx + ox, cy + oy)
            c, r = int((lon - lon0) / px), int((lat1 - lat) / px)
            if 0 <= c < ncols and 0 <= r < nrows:
                counts[rows[r][c]] += 1
        counts = Counter({legend[ch]: n for ch, n in counts.items()})
        total = sum(n for code, n in counts.items() if code != 0)
        if owner[i] >= 0 and total and 100 * counts[80] / total >= LAKE_MIN_PCT:
            water[i], owner[i], county[i], county_samples[i] = LAKE, WATER, -1, []
            lakes_from_cover += 1
            continue
        land = sum(n for code, n in counts.items() if code not in (0, 80))
        m, _ = mean_std(stats_land[i])
        cover[i] = dominant_cover(counts, land, m or 0.0)
        if land:
            for k, codes in PCT.items():
                pct[k][i] = round(100 * sum(counts[c] for c in codes) / land)
    print(f"    {len(lattice)} WorldCover points per hex; {lakes_from_cover} hexes turned into lakes (reservoirs)")

    # --- elevation, water depth classes and relief -------------------------------------------------
    elev = [0] * grid.size
    relief = [FLAT] * grid.size
    elev_max = [0] * grid.size
    valley_floor = no_elev = 0
    for i in range(grid.size):
        if water[i] == LAND:
            m, sd = mean_std(stats_land[i])
            if m is None:
                m, sd = mean_std(stats_all[i])
            if m is None:
                no_elev += 1
                continue
            elev[i] = round(m)
            relief[i] = classify_relief(m, sd)
            if relief[i] in (HILLS, MOUNTAINS) and is_valley_floor(samples_land[i]):
                relief[i] -= 1
                valley_floor += 1
            if samples_land[i]:
                elev_max[i] = max(0, round(max(samples_land[i])))
        elif water[i] == LAKE:
            elev[i] = 0
        else:
            if below_sea[i]:
                elev[i] = round(below_sum[i] / below_sea[i])
            else:
                elev[i] = -1
            near_land = any(water[j] == LAND for j in grid.neighbours(i))
            water[i] = COAST if near_land or elev[i] > COAST_DEPTH_M else OCEAN
    # A reservoir hex that touches the Caspian is coast, not a lake.
    for i in range(grid.size):
        if water[i] == LAKE and any(water[j] in (OCEAN, COAST) for j in grid.neighbours(i)) and lake_idx.locate(*grid.center(*grid.col_row(i))) < 0:
            water[i] = COAST
    rel = Counter(relief[i] for i in range(grid.size) if owner[i] >= 0)
    print(f"    {no_elev} land hexes without elevation; {valley_floor} valley floors eased; Azerbaijan relief {dict(sorted(rel.items()))}")

    # --- rivers ----------------------------------------------------------------------------------
    def on_land(pt):
        c = grid.cell_at(*pt)
        return c >= 0 and water[c] == LAND

    by_river: dict[tuple, list] = {}
    for r in ne["rivers"]:
        line = [proj(lon, lat) for lon, lat in r["line"]]
        if (r.get("featurecla") or "").startswith("Lake Centerline"):
            parts = [run for p in clip_polyline(line, width, height) for run in land_runs(p, on_land, HEX_RADIUS / 12)]
        else:
            parts = clip_polyline(line, width, height)
        by_river.setdefault((r["name"], r["rank"]), []).extend(parts)
    rivers = []
    for (name, rank), parts in by_river.items():
        for piece in join_lines(parts, HEX_RADIUS / 50):
            if sum(math.dist(a, b) for a, b in zip(piece, piece[1:])) < 1.0:
                continue
            pts = simplify(piece, HEX_RADIUS / 6)
            if len(pts) >= 2:
                rivers.append({"name": name, "rank": rank, "pts": [round(v, 1) for p in pts for v in p]})

    cover_table = [{"id": 0, "key": "none", "name": "None", "rule": "Water, or no WorldCover land pixels."}] + [
        {"id": cid, "key": key, "name": name, "color": color, "worldcover": codes, "rule": rule}
        for cid, key, name, color, codes, rule in COVER
    ]
    tables = {
        "water": WATER_TABLE,
        "relief": RELIEF_TABLE,
        "cover": cover_table,
        "notes": {"water": WATER_NOTE, "relief": RELIEF_NOTE, "cover": COVER_NOTE},
    }
    write_web(
        "world.json",
        {
            "version": 2,
            "grid": grid.to_dict(),
            "width": round(width, 1),
            "height": round(height, 1),
            "margin": round(margin, 1),
            "units_per_km": round(UNITS_PER_KM, 4),
            "projection": proj.to_dict(),
            "owner": owner,
            "county": county,
            "elev": elev,
            "elev_max": elev_max,
            "water": water,
            "relief": relief,
            "cover": cover,
            "pct": pct,
            "tables": tables,
            "states": [{"fips": g["fips"], "abbr": g["abbr"], "name": g["name"]} for g in regions],
            "counties": [{"geoid": r["id"], "name": r["name"]} for r in rayons],
            "rivers": rivers,
        },
    )
    save_interim(
        "_world",
        {
            "grid": grid.to_dict(),
            "projection": proj.to_dict(),
            "units_per_km": UNITS_PER_KM,
            "owner": owner,
            "county": county,
            "county_samples": county_samples,
            "states": [g["abbr"] for g in regions],
            "regions": regions,
            "counties": [r["id"] for r in rayons],
            "rayons": [{k: v for k, v in r.items() if k != "rings"} for r in rayons],
            "water": water,
            "cover": cover,
            "pct": pct,
        },
    )
