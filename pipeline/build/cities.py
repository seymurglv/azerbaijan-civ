"""Cities (one per Rayon) and the nation summary.

A City's banner sits on its Rayon's administrative centre (an OpenStreetMap town of the same name inside the
Rayon, or CENTRES), nudged onto the nearest hex of its own Rayon. Its footprint is every hex of the Rayon.
Population is the State Statistical Committee's figure for 1 January 2026; growth compares it with the 2019 census.
Yields are the committee's own per-Rayon figures (source ssc_stats, design decision Q22), in manat or visitors.
"""

from __future__ import annotations

import math

from ..core.geo import MapProjection
from ..core.hexgrid import HexGrid
from ..core.store import load_interim, write_web
from .regions import CAPITAL, CENTRES, SSC_NAMES

REQUIRES = ["_world", "ssc_population", "osm_places", "ssc_stats"]
PRODUCES = ["cities.json", "nation.json"]

YEAR, BASE_YEAR = 2026, 2019
# unit "usd" is the frontend's money format, drawn in manat (₼).
YIELDS = [
    {"key": "food", "icon": "y-food", "emoji": "🌾", "label": "Food", "color": "#7fbf3f", "unit": "usd", "industries": [],
     "description": "Gross agricultural output at current prices, {agriculture} (State Statistical Committee, DT_BB_228)."},
    {"key": "production", "icon": "y-production", "emoji": "⚙️", "label": "Production", "color": "#d9823b", "unit": "usd", "industries": [],
     "description": "Industrial output (works and services) at current prices, {industry} (DT_BC_019). Nakhchivan is "
     "published only as one total, so its rayons show no figure."},
    {"key": "gold", "icon": "y-gold", "emoji": "💰", "label": "Gold", "color": "#f2c94c", "unit": "usd", "industries": [],
     "description": "Income of the population, {income} (DT_BA_362). Nakhchivan is published only as one total, so its "
     "rayons show no figure."},
    {"key": "science", "icon": "y-science", "emoji": "🔬", "label": "Science", "color": "#4fa3e0", "unit": "usd", "industries": [],
     "description": "Gross spending on research and development, {research} (DT_AD_030). The committee lists only the "
     "rayons that have research organisations; the others count as ₼0."},
    {"key": "culture", "icon": "y-culture", "emoji": "🎭", "label": "Culture", "color": "#b07ce0", "unit": "visitors", "industries": [],
     "description": "Museum visitors plus professional-theatre attendance, {museum_visitors} (DT_AE_050, DT_AE_048). "
     "Rayons with no professional theatre count 0 theatre-goers."},
]
EMPTY = {"employed": None, "yields": {y["key"]: None for y in YIELDS}, "jobs": {}, "median_income": None, "median_rent": None,
         "home_value": None, "unemployment": None, "rent_burden": None, "gdp": None, "gdp_year": None}


def nearest_own_cell(grid: HexGrid, county: list[int], k: int, x: float, y: float, cells: list[int]) -> int:
    c = grid.cell_at(x, y)
    if c >= 0 and county[c] == k:
        return c
    return min(cells, key=lambda i: math.dist(grid.center(*grid.col_row(i)), (x, y)))


# Rayons occupied until 2020–2023: their registered population (the figure the committee publishes) is mostly
# displaced and lives elsewhere, so their panels carry this note (design decision Q24).
DISPLACED = {"agdam", "fuzuli", "xocali", "xocavend", "susa", "xankendi", "agdere", "kelbecer", "lacin", "qubadli", "cebrayil", "zengilan"}
DISPLACED_NOTE = "Registered population; many residents are still displaced."


def living(population, wage, income, physicians) -> dict:
    """The panels' "Living standards" rows: average monthly wage, income per resident per year, doctors per 10,000."""
    return {"wage": wage,
            "income_pc": round(income / population) if income is not None and population else None,
            "doctors_per_10k": round(physicians / population * 1e4, 1) if physicians is not None and population else None}


def yields_of(t: dict, rid: str) -> dict:
    """A Rayon's yields from the ssc_stats tables. A Rayon a table does not list at all counts 0 for research and
    theatre (they list only Rayons that have them); a listed but blank figure stays null."""
    def listed_or_zero(key):
        return t[key]["values"].get(rid, 0.0)
    museum, theatre = t["museum_visitors"]["values"].get(rid), listed_or_zero("theatre_visitors")
    return {"food": t["agriculture"]["values"].get(rid), "production": t["industry"]["values"].get(rid),
            "gold": t["income"]["values"].get(rid), "science": listed_or_zero("research"),
            "culture": museum + theatre if museum is not None and theatre is not None else None}


def build() -> None:
    world = load_interim("_world")
    stats = load_interim("ssc_stats")["tables"]
    pop = load_interim("ssc_population")
    places = load_interim("osm_places")["places"]
    grid = HexGrid(**world["grid"])
    p = world["projection"]
    proj = MapProjection(p["min_x"], p["max_y"], p["margin"], p["scale"])
    county, regions, rayons = world["county"], world["regions"], world["rayons"]
    by_id = {}
    for u in pop["units"]:
        rid = SSC_NAMES.get(u["label"])
        if rid is None:
            raise ValueError(f"unknown State Statistical Committee unit {u['label']!r}")
        by_id[rid] = u

    cities = []
    for k, r in enumerate(rayons):
        cells = [i for i, c in enumerate(county) if c == k]
        if not cells:
            print(f"    ! {r['name']} has no hexes")
            continue
        want = CENTRES.get(r["id"], r["name"])
        named = [pl for pl in places if pl["name"] == want]
        inside = [pl for pl in named if county[max(0, grid.cell_at(*proj(pl["lon"], pl["lat"])))] == k]
        if inside or named:
            pl = (inside or named)[0]
            x, y = proj(pl["lon"], pl["lat"])
        else:
            print(f"    ! no OpenStreetMap town {want!r}: banner at the rayon's middle")
            x = sum(grid.center(*grid.col_row(i))[0] for i in cells) / len(cells)
            y = sum(grid.center(*grid.col_row(i))[1] for i in cells) / len(cells)
        u = by_id.get(r["id"])
        population = round(u["pop_2026_thsd"] * 1000) if u and u["pop_2026_thsd"] is not None else None
        base = round(u["pop_2019_thsd"] * 1000) if u and u["pop_2019_thsd"] is not None else None
        region = regions[r["region"]]
        cities.append({
            "id": r["id"], "name": r["name"], "full": f"{r['name']}, {region['name']}",
            "states": [region["abbr"]], "metro": True, "capital": r["id"] == CAPITAL,
            "x": round(x, 1), "y": round(y, 1), "cell": nearest_own_cell(grid, county, k, x, y, cells),
            "population": population, **EMPTY,
            "employed": stats["employed"]["values"].get(r["id"]), "unemployment": stats["unemployment"]["values"].get(r["id"]),
            "yields": yields_of(stats, r["id"]),
            **living(population, *(stats[k]["values"].get(r["id"]) for k in ("wage", "income", "physicians"))),
            "note": DISPLACED_NOTE if r["id"] in DISPLACED else None,
            "area_km2": round(u["area_thsd_km2"] * 1000) if u and u["area_thsd_km2"] is not None else None,
            "growth": round(population / base - 1, 4) if population and base else None,
            "growth_years": [BASE_YEAR, YEAR],
            "counties": [r["id"]], "footprint": cells, "pop_series": None,
        })
    missing = sorted(set(by_id) - {c["id"] for c in cities})
    if missing:
        print(f"    ! with figures but not on the map (no outline): {missing}")

    cities.sort(key=lambda c: -(c["population"] or 0))
    def value(c, key):
        return c["yields"][key] if key in c["yields"] else c[key]

    for key in ("population", "growth", *(y["key"] for y in YIELDS)):
        ranked = sorted((c for c in cities if value(c, key) is not None), key=lambda c: (-value(c, key), -(c["population"] or 0)))
        for n, c in enumerate(ranked, 1):
            c.setdefault("ranks", {})[key] = n
    for c in cities:
        c.setdefault("ranks", {})
        others = [o for o in cities if o is not c and o["population"]]
        c["peers"] = [o["id"] for o in sorted(others, key=lambda o: abs(math.log(o["population"] / c["population"])))[:5]] if c["population"] else []
    write_web("cities.json", cities)

    total = pop["total"]
    write_web("nation.json", {
        "vintage": f"State Statistical Committee of Azerbaijan: population on 1 January {YEAR}, other figures for "
                   f"{stats['income']['year']}", "year": YEAR, "gdp_vintage": None,
        "nation": {"population": round(total["pop_2026_thsd"] * 1000), **EMPTY,
                   "employed": stats["employed"]["national"], "unemployment": stats["unemployment"]["national"],
                   **living(round(total["pop_2026_thsd"] * 1000), *(stats[k]["national"] for k in ("wage", "income", "physicians"))),
                   "yields": {"food": stats["agriculture"]["national"], "production": stats["industry"]["national"],
                              "gold": stats["income"]["national"], "science": stats["research"]["national"],
                              "culture": stats["museum_visitors"]["national"] + stats["theatre_visitors"]["national"]},
                   "growth": round(total["pop_2026_thsd"] / total["pop_2019_thsd"] - 1, 4), "growth_years": [BASE_YEAR, YEAR]},
        "yields": [{**y, "description": y["description"].format(**{k: d["year"] for k, d in stats.items()})} for y in YIELDS],
        "industries": {},
        "gdp_industries": {},
    })
    print(f"    {len(cities)} cities")
