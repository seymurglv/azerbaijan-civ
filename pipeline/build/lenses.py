"""Lenses = per-hex map overlays (design decision Q23).

Rayon statistics colour every hex of the Rayon the same (ADR 0001): nothing is spread or modelled inside a Rayon.
Land cover is measured per hex (ESA WorldCover). Earthquakes count USGS epicentres near each hex.
Values are null outside Azerbaijan and wherever the State Statistical Committee publishes no figure.
"""

from __future__ import annotations

import json
import math

from ..core.geo import MapProjection
from ..core.hexgrid import HexGrid
from ..core.paths import WEB_DATA
from ..core.store import load_interim, load_interim_payload, write_web

REQUIRES = ["_world", "cities.json", "ssc_stats", "usgs_earthquakes"]
PRODUCES = ["lenses.json"]

GROUPS = [
    {"id": "people", "name": "People"},
    {"id": "prosperity", "name": "Prosperity"},
    {"id": "life", "name": "Daily life"},
    {"id": "hazards", "name": "Hazards"},
    {"id": "land", "name": "Land"},
]
QUAKE_RADIUS_KM = 25
DISPLACED_NOTE = "Karabakh and East Zangezur: registered population; many residents are still displaced."


def nice(v: float, up: bool) -> float:
    """v rounded outward (up or down) to 2 significant digits."""
    if v == 0:
        return 0
    mag = 10 ** (math.floor(math.log10(abs(v))) - 1)
    return round((math.ceil if up else math.floor)(v / mag) * mag, 10)


def percentile_domain(values: list, log: bool) -> list[float] | None:
    """[2nd, 98th] percentile of the non-null hex values, rounded outward; positive values only on a log scale."""
    vals = sorted(v for v in values if v is not None and (v > 0 or not log))
    if not vals:
        return None
    lo, hi = vals[int(0.02 * (len(vals) - 1))], vals[int(0.98 * (len(vals) - 1))]
    lo, hi = nice(lo, False), nice(hi, True)
    return [lo, hi] if hi > lo else [lo, nice(vals[-1], True)]


DOMAIN_NOTE = " Colours span the 2nd–98th percentile of hexes; values beyond are drawn at the end colours."


def build() -> None:
    world = load_interim("_world")
    stats = load_interim("ssc_stats")["tables"]
    quakes_payload = load_interim_payload("usgs_earthquakes")
    cities = {c["id"]: c for c in json.loads((WEB_DATA / "cities.json").read_text())}
    grid = HexGrid(**world["grid"])
    p = world["projection"]
    proj = MapProjection(p["min_x"], p["max_y"], p["margin"], p["scale"])
    county, rayons = world["county"], world["rayons"]
    rid_of = [rayons[k]["id"] if k is not None and k >= 0 else None for k in county]

    def per_person(num, den, k=1):
        return round(num / den * k, 2) if num is not None and den else None

    by_rayon = {}  # lens id → {rayon id: value}
    for rid, c in cities.items():
        pop = c["population"]
        by_rayon.setdefault("density", {})[rid] = per_person(pop, c["area_km2"])
        by_rayon.setdefault("growth", {})[rid] = c["growth"]
        by_rayon.setdefault("wage", {})[rid] = stats["wage"]["values"].get(rid)
        by_rayon.setdefault("unemployment", {})[rid] = stats["unemployment"]["values"].get(rid)
        by_rayon.setdefault("income", {})[rid] = per_person(stats["income"]["values"].get(rid), pop)
        by_rayon.setdefault("doctors", {})[rid] = per_person(stats["physicians"]["values"].get(rid), pop, 10000)

    def rayon_values(lid):
        return [by_rayon[lid].get(r) if r else None for r in rid_of]

    y = {k: d["year"] for k, d in stats.items()}
    lenses = [
        {"id": "density", "group": "people", "name": "Population", "icon": "l-people", "emoji": "👥",
         "unit": "people / km²", "format": "int", "scale": "log", "higher_is": "neutral",
         "ramp": ["#1b1035", "#4b2377", "#9a3b8a", "#e0645e", "#f9b24a", "#fff3a8"], "source": "ssc_population",
         "description": "Residents on 1 January 2026 per km² of the rayon's official area (State Statistical Committee "
         "table 1.15). Every hex of a rayon shows the rayon's figure.", "note": DISPLACED_NOTE},
        {"id": "growth", "group": "people", "name": "Growth", "icon": "l-growth", "emoji": "📈",
         "unit": "population change since 2019", "format": "pct", "scale": "linear", "higher_is": "neutral",
         "ramp": ["#3b0f4f", "#7b2f6e", "#b85a78", "#e39a7c", "#f6d38f", "#fbfbc4"], "source": "ssc_population",
         "description": "Population on 1 January 2026 compared with the 2019 census (State Statistical Committee "
         "table 1.15).", "note": DISPLACED_NOTE},
        {"id": "wage", "group": "prosperity", "name": "Wage", "icon": "l-wage", "emoji": "💼",
         "unit": "average monthly wage, ₼", "format": "usd", "scale": "linear", "higher_is": "good",
         "ramp": ["#3a1c0b", "#7a4413", "#b8781f", "#e3b23c", "#f6e27f", "#fffbe0"], "source": "ssc_stats",
         "description": f"Average monthly nominal wage of employees, {y['wage']} (State Statistical Committee, "
         "DT_AB_080). No figures are published for Nakhchivan's rayons."},
        {"id": "unemployment", "group": "prosperity", "name": "Unemployment", "icon": "l-unemployment", "emoji": "🪧",
         "unit": "unemployment rate", "format": "pct", "scale": "linear", "higher_is": "bad",
         "ramp": ["#03051a", "#4c1d4b", "#a11a5b", "#e83f3f", "#f69c73", "#faebdd"], "source": "ssc_stats",
         "description": f"Unemployment rate, {y['unemployment']} (State Statistical Committee, DT_AB_076). No figures "
         "are published for Nakhchivan's rayons, Xankəndi or Ağdərə."},
        {"id": "income", "group": "prosperity", "name": "Income", "icon": "l-income", "emoji": "💵",
         "unit": "income per resident per year, ₼", "format": "usd", "scale": "log", "higher_is": "good",
         "ramp": ["#2a1408", "#6b3a12", "#a8691c", "#d9a032", "#f2d36a", "#fff6cf"], "source": "ssc_stats",
         "description": f"Income of the population, {y['income']} (State Statistical Committee, DT_BA_362), divided by "
         "residents on 1 January 2026. No figures are published for Nakhchivan's rayons.", "note": DISPLACED_NOTE},
        {"id": "doctors", "group": "life", "name": "Doctors", "icon": "l-doctors", "emoji": "🩺",
         "unit": "doctors per 10,000 people", "format": "float", "scale": "log", "higher_is": "good",
         "ramp": ["#071a2b", "#123f5c", "#1d6f86", "#38a3a5", "#80cfa9", "#d8f3dc"], "source": "ssc_stats",
         "description": f"Physicians on 1 January {y['physicians']} (State Statistical Committee, DT_AF_045) per 10,000 "
         "residents. Doctors are counted where they work, so rayons around a big hospital town look thin.",
         "note": DISPLACED_NOTE},
    ]
    for lens in lenses:
        lens["values"] = rayon_values(lens["id"])

    # Earthquakes: USGS epicentres within QUAKE_RADIUS_KM of each Azerbaijani hex's centre.
    quakes = [proj(q["lon"], q["lat"]) for q in quakes_payload["data"]["quakes"]]
    r = QUAKE_RADIUS_KM * world["units_per_km"]
    counts = []
    for i, rid in enumerate(rid_of):
        if rid is None:
            counts.append(None)
            continue
        cx, cy = grid.center(*grid.col_row(i))
        counts.append(sum(1 for x, y_ in quakes if abs(x - cx) < r and abs(y_ - cy) < r and math.hypot(x - cx, y_ - cy) <= r))
    lenses.append({
        "id": "earthquakes", "group": "hazards", "name": "Earthquakes", "icon": "l-earthquakes", "emoji": "〽️",
        "unit": f"M4+ earthquakes within {QUAKE_RADIUS_KM} km since 2000", "format": "int", "scale": "linear",
        "higher_is": "bad", "ramp": ["#1a0d05", "#4a1c0a", "#8c3311", "#cc5a1f", "#f0954a", "#fde0b5"],
        "source": "usgs_earthquakes",
        "description": f"Earthquakes of magnitude 4 or more ({quakes_payload['vintage']}) with an epicentre within "
        f"{QUAKE_RADIUS_KM} km of the hex's centre, offshore ones included.",
        "note": "Counts epicentres, not damage: most magnitude-4 quakes are felt but harmless.", "values": counts,
    })

    pct, cover = world["pct"], world["cover"]
    for lid, keys, name, icon, emoji, ramp, what in [
        ("forest", ["forest"], "Forest", "l-forest", "🌲", ["#0b1f0f", "#14401c", "#1f6b2b", "#3a9443", "#7fc07a", "#d5efcd"],
         "tree cover (WorldCover class 10)"),
        ("farmland", ["crop"], "Farmland", "l-farmland", "🚜", ["#141d05", "#2f4510", "#557019", "#84a02a", "#b8cf55", "#eef7b8"],
         "cropland (WorldCover class 40; pasture is mapped as grassland and not counted)"),
        ("developed", ["developed"], "Built-up", "l-developed", "🏙️", ["#121218", "#2c2c3c", "#4b4b66", "#727294", "#a3a3c2", "#e2e2f0"],
         "buildings, roads and other built-up land (WorldCover class 50)"),
    ]:
        lenses.append({
            "id": lid, "group": "land", "name": name, "icon": icon, "emoji": emoji, "unit": "share of land",
            "format": "pct", "scale": "linear", "higher_is": "neutral", "ramp": ramp, "source": "worldcover",
            "description": f"Share of the hex's land that is {what}, ESA WorldCover 2021.",
            "values": [round(sum(pct[k][i] for k in keys) / 100, 2) if rid_of[i] and cover[i] else None for i in range(grid.size)],
        })

    for lens in lenses:
        lens["domain"] = percentile_domain(lens["values"], lens["scale"] == "log")
        lens["description"] += DOMAIN_NOTE
        print(f"    {lens['id']:13} {sum(v is not None for v in lens['values'])} hexes, domain {lens['domain']}")
    groups = [g for g in GROUPS if any(l["group"] == g["id"] for l in lenses)]
    write_web("lenses.json", {"vintage": "State Statistical Committee (2025–2026), ESA WorldCover 2021, USGS",
                              "groups": groups, "lenses": lenses})
