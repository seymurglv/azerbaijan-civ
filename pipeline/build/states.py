"""Economic regions (world.json's "states"): population, growth, yields, land-cover shares and a label anchor.

Yields, employment and unemployment are the State Statistical Committee's own economic-region rows (so Nakhchivan has
figures even where its rayons do not); population and growth add up the region's Rayons.

The label anchor is the region's "pole of inaccessibility" on the hex map (the hex farthest from the border, by hex
steps, or one nearly as deep that fits a bigger name), turned along the region's long axis when that helps, and sized
to fit the run of the region's own hexes through the anchor. Copied from Karpathy's usaciv (pipeline/build/states.py).
"""

from __future__ import annotations

import math
from collections import deque

from ..core.hexgrid import HexGrid
from ..core.store import load_interim, write_web
from .cities import BASE_YEAR, DISPLACED_NOTE, EMPTY, YEAR, YIELDS, living
from .regions import SSC_NAMES

REQUIRES = ["_world", "cities.json", "ssc_population", "ssc_stats"]
PRODUCES = ["states.json"]

MIN_LABEL_KM, MAX_LABEL_KM = 14.0, 110.0  # suggested font height range, map units
PCT_KEYS = ["forest", "crop", "pasture", "grass", "shrub", "wetland", "developed"]


def label_anchor(grid: HexGrid, owner: list[int], s: int, name: str) -> dict | None:
    """{x, y, angle, size} for state index `s`, or None if it owns no hex (e.g. DC).

    angle: degrees, clockwise on screen (y down), in (-90, 90]. size: suggested font height in map km.
    """
    cells = [i for i, o in enumerate(owner) if o == s]
    if not cells:
        return None
    # Multi-source BFS from the border hexes inward.
    dist = {}
    queue = deque()
    for c in cells:
        nb = grid.neighbours(c)
        if len(nb) < 6 or any(owner[n] != s for n in nb):
            dist[c] = 0
            queue.append(c)
    while queue:
        c = queue.popleft()
        for n in grid.neighbours(c):
            if owner[n] == s and n not in dist:
                dist[n] = dist[c] + 1
                queue.append(n)
    pts = {c: grid.center(*grid.col_row(c)) for c in cells}
    mx = sum(p[0] for p in pts.values()) / len(cells)
    my = sum(p[1] for p in pts.values()) / len(cells)

    # Principal axis of the hex centres. Labels stay horizontal unless tilting them
    # along a clearly elongated state (at most 45°) allows a much bigger name.
    sxx = sum((p[0] - mx) ** 2 for p in pts.values())
    syy = sum((p[1] - my) ** 2 for p in pts.values())
    sxy = sum((p[0] - mx) * (p[1] - my) for p in pts.values())
    theta = 0.5 * math.atan2(2 * sxy, sxx - syy)  # (-90°, 90°], clockwise on screen
    angles = [0.0] + ([theta] if 1 <= abs(math.degrees(theta)) <= 45 else [])
    step = grid.radius / 4

    def reach(x: float, y: float, ux: float, uy: float) -> float:
        """Distance (km) from (x, y) along (ux, uy) before leaving the state's hexes."""
        t = 0.0
        while True:
            c = grid.cell_at(x + (t + step) * ux, y + (t + step) * uy)
            if c < 0 or owner[c] != s:
                return t + step / 2
            t += step

    def fit(c: int, t: float) -> float:
        """Font height (km) for a label centred on hex c at angle t: ~0.6 em per character
        over 90% of the local run through c, and no taller than 80% of the local breadth.
        The run is then re-measured along the label's top and bottom edges (twice), so the
        whole box, not just its centre line, stays inside the state."""
        (x, y), ux, uy = pts[c], math.cos(t), math.sin(t)
        across = 2 * min(reach(x, y, -uy, ux), reach(x, y, uy, -ux))
        h, offsets = 0.8 * across, [0.0]
        for _ in range(3):
            along = min(
                2 * min(reach(x - o * uy, y + o * ux, ux, uy), reach(x - o * uy, y + o * ux, -ux, -uy))
                for o in offsets
            )
            h = min(h, 0.9 * along / (0.6 * max(len(name), 4)))
            offsets = [0.0, h / 2, -h / 2]
        return h

    # Candidates: the pole of inaccessibility and hexes nearly as deep; pick the one (and angle)
    # that fits the biggest label, a tilted label only if it is 25% bigger than a flat one.
    far = max(dist.values())
    best = None
    for c in cells:
        if dist[c] < far - 1:
            continue
        for t in angles:
            size = fit(c, t) / (1.25 if t else 1.0)
            score = (round(size), -math.hypot(pts[c][0] - mx, pts[c][1] - my))
            if best is None or score > best[0]:
                best = (score, c, t, size * (1.25 if t else 1.0))
    _, pole, angle, size = best
    px, py = pts[pole]
    return {
        "x": round(px, 1),
        "y": round(py, 1),
        "angle": round(math.degrees(angle), 1),
        "size": round(max(MIN_LABEL_KM, min(MAX_LABEL_KM, size)), 1),
    }


def build() -> None:
    import json

    from ..core.paths import WEB_DATA

    world = load_interim("_world")
    grid = HexGrid(**world["grid"])
    owner, cover, pct = world["owner"], world["cover"], world["pct"]
    cities = json.loads((WEB_DATA / "cities.json").read_text())
    # 2019 census populations. Ağdərə (re-created 2023) has none: its 2019 residents were counted in Tərtər, Kəlbəcər
    # and Xocalı, so a region's growth sets all its 2026 residents against the 2019 figures that exist.
    base = {SSC_NAMES[u["label"]]: u["pop_2019_thsd"] * 1000 for u in load_interim("ssc_population")["units"]
            if u["pop_2019_thsd"] is not None}
    stats = load_interim("ssc_stats")["tables"]

    def region_value(key, abbr, listed_only=False):
        """The committee's figure for the region; research and theatre tables list only regions that have any."""
        regions = stats[key]["regions"]
        return regions.get(abbr, 0.0) if listed_only else regions.get(abbr)

    out = []
    for s, reg in enumerate(world["regions"]):
        members = [c for c in cities if c["states"] == [reg["abbr"]]]
        pops = [c["population"] for c in members if c["population"] is not None]
        cells = [i for i, o in enumerate(owner) if o == s and cover[i] > 0]
        land = {k: round(sum(pct[k][i] for i in cells) / len(cells) / 100, 3) for k in PCT_KEYS} if cells else None
        abbr, population = reg["abbr"], sum(pops) if pops else None
        base_pop = sum(base.get(c["id"], 0) for c in members)
        museum, theatre = region_value("museum_visitors", abbr), region_value("theatre_visitors", abbr, True)
        out.append({
            "fips": reg["fips"], "abbr": abbr, "name": reg["name"], "name_en": reg["name_en"],
            "population": population, "rayons": [c["id"] for c in members], **EMPTY,
            "employed": region_value("employed", abbr), "unemployment": region_value("unemployment", abbr),
            "yields": {"food": region_value("agriculture", abbr), "production": region_value("industry", abbr),
                       "gold": region_value("income", abbr), "science": region_value("research", abbr, True),
                       "culture": museum + theatre if museum is not None and theatre is not None else None},
            **living(population, *(region_value(k, abbr) for k in ("wage", "income", "physicians"))),
            "note": DISPLACED_NOTE.replace("Registered", "Includes the registered") if any(c["note"] for c in members) else None,
            "growth": round(population / base_pop - 1, 4) if population and base_pop else None, "growth_years": [BASE_YEAR, YEAR],
            "label": label_anchor(grid, owner, s, reg["name"]), "land": land, "energy": None,
        })

    for r in out:
        r["ranks"] = {y["key"]: None for y in YIELDS}
    for key in (y["key"] for y in YIELDS):
        ranked = sorted((r for r in out if r["yields"][key] is not None), key=lambda r: (-r["yields"][key], -(r["population"] or 0)))
        for n, r in enumerate(ranked, 1):
            r["ranks"][key] = n
    write_web("states.json", out)
