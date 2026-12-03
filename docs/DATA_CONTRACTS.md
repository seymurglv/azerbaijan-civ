# Data contracts (v2)

The pipeline (Python, `pipeline/`) and the browser (`web/js`) agree on these files in `web/data/`. Change a contract here
first, then on both sides. The JSON layout is the one of Karpathy's "USA Civ", whose frontend this project reuses, so
some key names are kept from it: **"states" are Azerbaijan's 14 economic regions, "counties" and cities.json "cities"
are its 75 rayons and cities of republican subordination (one City per rayon), and money in a field or format named
"usd" is in manat (₼).**

* **Coordinates** are map units: an Albers equal-area projection of Azerbaijan (`pipeline/core/geo.py`), origin top-left,
  y **down**, scaled by world.json `units_per_km` (7.1429 units per km, so a hex's 25-unit radius is 3.5 km and a hex
  covers about 32 km²).
* **Per-cell arrays** have length `grid.cols * grid.rows`, index `row * cols + col` (pointy-top, odd-r layout, see
  `pipeline/core/hexgrid.py` ⇄ `web/js/hex.js`).
* **`null` means "no data".** Never write `0` as a stand-in for unknown. Two zeros are real by the source's own rule: the
  committee's research-spending and theatre tables list only units that have any, so a unit they leave out counts 0.

## Pipeline conventions

* **Sources** (`pipeline/sources/*.py`) are discovered automatically: any `Source` subclass with
  `info = SourceInfo(id, title, publisher, homepage, license, description, used_for)`. `process()` returns a dict that
  may include `"vintage"` (str) and `"_files"` (raw files, relative to `data/raw/<id>/`, that this processing used; the
  Almanac cites only those). The result is saved as the interim `data/interim/<id>.json`.
* **Builders** (`pipeline/build/*.py`) are discovered automatically: a module with `REQUIRES`, `PRODUCES` and `build()`.
  They run in dependency order; `catalog` (sources.json) has `RUN_LAST = True`. Interims made by builders start with
  `_`. Modules without `build()` are helpers (`regions.py`: the 14 regions, their rayons and the committee's labels).
* The **`_world` interim** (made by `world`) holds `grid`, `projection` (`MapProjection` arguments), `units_per_km`,
  `owner`, `county`, `water`, `cover`, `pct` (as in world.json), `county_samples` (for each Azerbaijani cell the rayon
  index of its 7 sample points, centre first, `-1` for a point outside every rayon; `[]` for other cells), `states`
  (region abbrs in world.json order), `regions` (`{fips, abbr, name, name_en}`), `counties` (rayon ids in world.json
  order) and `rayons` (`{id, name, region}`, `region` = index into `regions`). A cell is Azerbaijani land when
  `owner[cell] >= 0`.
* Python uses the standard library plus `xlrd` (for the committee's `.xls` population table). Downloads go through
  `Source.download()` (or `Source.download_prefix()` for the leading block of a big sorted file), which cache them and
  record provenance in `data/raw/<id>/manifest.json`; `Source.discard(rel_path)` forgets a cached file that turned out
  to be bad. Under `--offline` sources use only cached files; downloading a file that is not cached raises `OfflineError`.
* **Builder checks.** Any module in `pipeline/build/` may define `check(web_dir: Path) -> list[(level, message)]`, level
  one of `PASS`, `NOTE`, `WARN`, `FAIL`. `pipeline check` runs them after its own checks (section "builder checks", each
  line prefixed with the module name), so a new builder never edits `pipeline/check.py`. Read only `web_dir`, report a
  missing output as a NOTE, and validate your file against this document. A check that raises is reported as a FAIL.

## world.json

```jsonc
{
  "version": 2,
  "grid": {"radius": 25.0, "cols": 100, "rows": 91},
  "width": 4272.6, "height": 3371.6, "margin": 285.7,   // map units; the margin is 40 km around Azerbaijan
  "units_per_km": 7.1429,                               // map units per km (the frontend assumes 1 if absent)
  "projection": {"min_x": -1796.0, "max_y": 1407.5, "margin": 285.7, "scale": 7.1429,
                 "albers": {"lat1": 39.0, "lat2": 41.3, "lat0": 40.15, "lon0": 47.7}},
  "owner":  [int],   // -1 water, -2 foreign land (Russia, Georgia, Armenia, Iran, Türkiye), >= 0 index into states
  "county": [int],   // index into counties (the hex's rayon); -1 exactly where owner < 0
  "elev":   [int],   // metres. Land: mean of the hex's terrain-tile samples at or above -40 m (all samples if none;
                     // 0 if it has none). Sea: mean depth of the samples below the Caspian's surface (-28 m),
                     // measured from that surface, so <= 0; -1 if none is below it. Lakes: 0
  "elev_max": [int], // metres, the highest land sample in the hex, never below 0 (0 for water); the art uses it for snow
  "water":  [int],   // 0 land, 1 sea, 2 coast, 3 lake (see tables.water)
  "relief": [int],   // 0 flat, 1 hills, 2 mountains, 3 peaks (see tables.relief); 0 for water
  "cover":  [int],   // land-cover id (see tables.cover) of every land hex, Azerbaijani or foreign; 0 for water
  "pct": {           // share of the hex's WorldCover land points, 0..100 ints, every land hex; 0 on water
    "forest": [int], "crop": [int], "pasture": [int], "grass": [int], "shrub": [int],
    "wetland": [int], "developed": [int]
  },
  "tables": {
    "water":  [{"id": 0, "name": "Land", "rule": "..."}, {"id": 1, "name": "Sea", "color": "#1b4266", "rule": "..."}, ...],
    "relief": [{"id": 0, "name": "Flat", "rule": "..."}, ...],
    "cover":  [{"id": 1, "key": "forest_deciduous", "name": "Broadleaf forest", "color": "#4f7a35", "worldcover": [10],
                "rule": "..."}, ...],
    "notes":  {"water": "...", "relief": "...", "cover": "..."}   // how each table was made, for the Almanac
  },
  "states":   [{"fips": "01", "abbr": "BA", "name": "Bakı"}],     // the 14 economic regions
  "counties": [{"geoid": "baki", "name": "Bakı"}],               // the 75 rayons; geoid is the rayon id
  "rivers":   [{"name": "Kura", "rank": 8.0, "pts": [x0, y0, x1, y1, ...]}]
}
```

* **Economic regions** (`states`, in this order, `fips` "01" … "14"): BA Bakı, AX Abşeron-Xızı, DS Dağlıq Şirvan,
  GD Gəncə-Daşkəsən, QR Qarabağ, QT Qazax-Tovuz, QX Quba-Xaçmaz, LA Lənkəran-Astara, MA Mərkəzi Aran, MM Mil-Muğan,
  SZ Şəki-Zaqatala, EZ Şərqi Zəngəzur, NX Naxçıvan, SS Şirvan-Salyan (`pipeline/build/regions.py`).
* **Rayons** (`counties`) are grouped by region in that order. Each hex belongs to the rayon most of its 7 sample points
  (centre + 6) fall in, on the State Statistical Committee's own outlines (source `ssc_rayons`).
* **Land and water**: a hex is land when at least 4 of its 7 points fall on a rayon or a Natural Earth country; it is
  Azerbaijani (`owner >= 0`) when its rayon points outnumber its foreign ones (a tie is Azerbaijani unless the centre
  point is foreign). Other hexes are water: **lake** when more of its water points are on a Natural Earth lake than on
  the sea, else the Caspian, **coast** when next to land or
  less than 200 m deep and **sea** otherwise. An Azerbaijani hex with at least 50% WorldCover permanent water becomes a
  lake (reservoirs such as Mingəçevir), or coast if it touches the Caspian. A sea hex above the Caspian's level with at
  least 4 land neighbours becomes land (outline gaps).
* **Relief** from the standard deviation of elevation in the hex: hills ≥ 60 m, mountains ≥ 180 m (or mean ≥ 2,300 m),
  peaks at mean ≥ 2,800 m. A hill or mountain hex whose lower 60% of samples is flat lowland (spread < 60 m, under
  400 m) is eased one class (valley floors).
* **Cover ids** (fixed): 0 none · 1 forest_deciduous · 2 forest_evergreen · 3 forest_mixed · 4 scrub (scrub & desert) ·
  5 grassland · 6 pasture · 7 cropland · 8 wetland · 9 urban · 10 barren · 11 ice. ESA WorldCover does not separate
  forest types or pasture, so 2, 3 and 6 never occur and `pct.pasture` is always 0 (pasture counts as grassland). A
  hex's cover is the largest WorldCover group among its land points; it is **urban** when built-up (class 50) is ≥ 30%;
  bare ground (60) is barren at a mean elevation of 1,500 m or more, else scrub & desert. `pct` groups:
  forest 10, crop 40, grass 30 + 100, shrub 20 + 60, wetland 90 + 95, developed 50.
* **Rivers** are Natural Earth 1:10m rivers, clipped to the map; lake centerlines are kept only where they cross land
  hexes. `rank` is Natural Earth's scale rank (a whole number, written as `8.0`; smaller = more important).

## cities.json

One City per rayon (75), sorted by population, descending. Ağdam:

```jsonc
{
  "id": "agdam",                    // rayon id: lowercase ASCII, also world.json counties[].geoid
  "name": "Ağdam", "full": "Ağdam, Qarabağ",          // full = name, economic region
  "states": ["QR"], "metro": true, "capital": false,  // states: [its region]; metro always true; capital: Bakı only
  "x": 1613.6, "y": 1815.7,         // the rayon's administrative centre (map units)
  "cell": 4837,                     // the hex the banner sits on, always in the City's own rayon
  "population": 176400,             // 1 January 2026, table 1.15
  "employed": 81992,                // persons employed at the end of the year (DT_AB_073), or null
  "yields": {"food": 251414100, "production": 1002670300, "gold": 145914300, "science": 0, "culture": 23800},
  "jobs": {}, "median_income": null, "median_rent": null, "home_value": null, "rent_burden": null,
  "gdp": null, "gdp_year": null,    // always empty/null: no such figures by rayon (the frontend reads the keys)
  "unemployment": 0.079,            // 0..1 (DT_AB_076), or null
  "wage": 740.5,                    // average monthly nominal wage, ₼ (DT_AB_080), or null
  "income_pc": 827,                 // income of the population (DT_BA_362) ÷ population, ₼ per resident per year
  "doctors_per_10k": 6.0,           // physicians (DT_AF_045) per 10,000 residents
  "note": "Registered population; many residents are still displaced.",   // or null
  "area_km2": 1090,                 // official area, table 1.15 (includes Caspian islands)
  "growth": 0.0092, "growth_years": [2019, 2026],
  "counties": ["agdam"],            // [its own id]
  "footprint": [4438, 4439, 4536, "..."],   // every hex of the rayon, sorted
  "pop_series": null,               // always null
  "ranks": {"population": 12, "growth": 70, "food": 20, "production": 4, "gold": 51, "science": 16, "culture": 13},
  "peers": ["xacmaz", "tovuz", "quba", "sabirabad", "seki"]
}
```

* **Position**: `x`, `y` are an OpenStreetMap town with the rayon's name inside the rayon, or its centre where the
  name differs (Abşeron: Xırdalan, Kəngərli: Qıvraq, Sədərək: Heydərabad); the hex at that point, or the nearest hex
  of the same rayon, is `cell`.
* **Yields** (all State Statistical Committee, latest year, see nation.json `yields`): food = gross agricultural output,
  production = industrial output, gold = income of the population (all ₼), science = research spending (₼; a rayon
  the table leaves out counts 0), culture = museum visitors + professional-theatre attendance (a rayon without a
  theatre counts 0 theatre-goers). Nakhchivan's rayons have no production, gold, wage, income, employment or
  unemployment figures (only the autonomous republic's total is published): those are null.
* **`note`** marks the 12 rayons of Karabakh and East Zangezur occupied until 2020–2023, whose registered population
  is mostly still displaced.
* **`ranks`**: rank among all 75 Cities for `population`, `growth` (1 = fastest growing) and each yield key, 1 = highest,
  ties broken by population. A key is **absent** when the City's value is null; the ranks present for a key are a
  permutation of 1..N.
* **`peers`**: the 5 other Cities whose population is closest to this one's, by ratio (|log(p / q)|), nearest first.

**Growth** (cities, states and `nation.nation`): `growth = population(1 January 2026) / population(2019 census) − 1`,
a fraction (0.0092 = +0.92%), over `growth_years = [2019, 2026]`, both from table 1.15. The window is the same in every
file and ends at nation.json `year`. A City's growth is null when the 2019 census has no figure for it (Ağdərə,
re-created in 2023). Rates range from −3.5% (Tərtər) to +46% (Sədərək); Karabakh's are changes in registered population.

## states.json

The 14 economic regions, in world.json `states` order. Qarabağ:

```jsonc
{
  "fips": "05", "abbr": "QR", "name": "Qarabağ", "name_en": "Karabakh",
  "population": 751100,             // sum of its Cities
  "rayons": ["agdam", "berde", "..."],
  "employed": 359721, "yields": {"food": 1647516400, "production": 1328598100, "gold": 2197910700, "science": 0, "culture": 133300},
  "jobs": {}, "median_income": null, "median_rent": null, "home_value": null, "rent_burden": null, "gdp": null, "gdp_year": null,
  "unemployment": 0.067, "wage": 725.3, "income_pc": 2926, "doctors_per_10k": 9.9,
  "note": "Includes the registered population; many residents are still displaced.",   // QR and EZ, else null
  "growth": 0.0534, "growth_years": [2019, 2026],
  "label": {"x": 1710.4, "y": 1762.5, "angle": 0.0, "size": 110.0},
  "land": {"forest": 0.197, "crop": 0.368, "pasture": 0.0, "grass": 0.339, "shrub": 0.073, "wetland": 0.008, "developed": 0.015},
  "energy": null,                   // always null
  "ranks": {"food": 2, "production": 3, "gold": 10, "science": 9, "culture": 5}
}
```

* Yields, `employed`, `unemployment` and `wage` are the committee's own economic-region rows, so Naxçıvan has figures
  even where its rayons do not. `income_pc` and `doctors_per_10k` divide the region's figure by its population.
* **`growth`** sets the region's 2026 population against the 2019 census figures of its Cities that have one (Ağdərə's
  2019 residents were counted in Tərtər, Kəlbəcər and Xocalı). Every region has a rate.
* **`ranks`**: `{yieldKey: 1..14}`, 1 = largest, `null` where the yield is null.
* **`label`**: a suggested anchor for the region's name, at the hex farthest from its border (or one nearly as deep
  that fits a bigger name): `angle` in degrees clockwise, `size` a font height in map units, clamped to 14..110. The
  frontend may compute its own.
* **`land`**: land-cover shares as **0..1 fractions**, the mean of world.json `pct` over the region's hexes with
  `cover > 0`. Keys are the `pct` keys.

## nation.json

```jsonc
{
  "vintage": "State Statistical Committee of Azerbaijan: population on 1 January 2026, other figures for 2025",
  "year": 2026, "gdp_vintage": null,
  "nation": { /* the same economic fields as a City: population 10262400 (the committee's national row), employed,
                 yields, jobs, unemployment, wage, income_pc, doctors_per_10k, growth, growth_years, ... */ },
  "yields": [{"key": "food", "icon": "y-food", "emoji": "🌾", "label": "Food", "color": "#7fbf3f",
              "unit": "usd", "industries": [], "description": "Gross agricultural output at current prices, 2025 ..."}],
  "industries": {}, "gdp_industries": {}
}
```

`yields` lists food, production, gold, science and culture in that order. `unit` is `"usd"` (manat) or `"visitors"`
(culture); `description` names the committee table and year. The nation's yields are the committee's national rows.

## lenses.json

Per-hex map overlays, built by `pipeline/build/lenses.py`.

```jsonc
{
  "vintage": "State Statistical Committee (2025–2026), ESA WorldCover 2021, USGS",
  "groups": [{"id": "people", "name": "People"}, {"id": "prosperity", "name": "Prosperity"}, {"id": "life", "name": "Daily life"},
             {"id": "hazards", "name": "Hazards"}, {"id": "land", "name": "Land"}],
  "lenses": [{
    "id": "density", "group": "people", "name": "Population", "icon": "l-people", "emoji": "👥",
    "unit": "people / km²", "format": "int",     // int | usd (₼) | pct (0..1 fractions) | float | minutes | years | category
    "scale": "log", "domain": [8.2, 1200],       // log | linear; domain = 2nd–98th percentile of the hex values
    "ramp": ["#1b1035", "..."], "higher_is": "neutral",   // good | bad | neutral
    "source": "ssc_population",                  // a sources.json id
    "description": "...",
    "note": "Karabakh and East Zangezur: registered population; many residents are still displaced.",   // optional caveat
    "values": [number|null]                      // per cell; null outside Azerbaijan
  }]
}
```

| id | group | format | values | source |
|---|---|---|---|---|
| `density` | people | int, log | the rayon's residents per km² of official area | `ssc_population` |
| `growth` | people | pct | the rayon's `growth` | `ssc_population` |
| `wage` | prosperity | usd | average monthly wage, ₼ | `ssc_stats` |
| `unemployment` | prosperity | pct | unemployment rate | `ssc_stats` |
| `income` | prosperity | usd, log | income of the population per resident per year, ₼ | `ssc_stats` |
| `doctors` | life | float, log | physicians per 10,000 residents | `ssc_stats` |
| `earthquakes` | hazards | int | M4+ epicentres within 25 km of the hex's centre since 2000, offshore included | `usgs_earthquakes` |
| `forest` | land | pct | WorldCover tree-cover share of the hex's land | `worldcover` |
| `farmland` | land | pct | cropland share | `worldcover` |
| `developed` | land | pct | built-up share | `worldcover` |

* Rayon statistics colour every hex of the rayon the same (ADR 0001); nothing is spread or modelled inside a rayon.
  They are null where the committee publishes no figure (Nakhchivan's rayons for wage, unemployment and income;
  Xankəndi and Ağdərə for unemployment; Ağdərə for growth).
* Domains are rounded outward to 2 significant digits; every description ends with a sentence saying so.
* **Categorical lenses** (`"format": "category"`, none today): each value is an index into
  `"categories": [{"id", "name", "color"}]` (≥ 2), `ramp` is the categories' colours in order, `"scale": "linear"`,
  `"domain": [0, n - 1]`.

## sources.json

A list of `{id, title, publisher, homepage, license, description, used_for, vintage, files: [{file, url, retrieved,
sha256, bytes}]}`, one per source, built by `pipeline/build/catalog.py`. `files` lists the raw files the latest
`process()` used, or every manifest entry if it did not say. The sources:

| id | what | used for |
|---|---|---|
| `ssc_rayons` | State Statistical Committee web map, rayon outlines (2024) | rayon borders, region membership, Azerbaijan's land |
| `ssc_population` | Committee table 1.15: area and population, 2019 census and 1 January 2026 | population, growth, density |
| `ssc_stats` | Committee open-data API: income, agriculture, industry, R&D, museums, theatres, physicians, wage, unemployment, employment | yields and the economic lenses |
| `osm_places` | OpenStreetMap towns and cities | City banner positions only |
| `natural_earth` | Natural Earth 1:10m countries, lakes, rivers (v5.1.2) | neighbouring countries, Caspian and lakes, rivers |
| `terrain_tiles` | Tilezen terrain tiles, zoom 8 | elevation, relief, Caspian depth |
| `worldcover` | ESA WorldCover 2021 (v200) | land cover, lakes and reservoirs |
| `usgs_earthquakes` | USGS ComCat, M4+ since 2000 | earthquakes lens |

## Files this project does not produce

The frontend can load these optional files but runs without them (a missing file loads as `null`): `resources.json`,
`counties.json`, and the map-layer files `infrastructure.json`, `military.json`, `wonders.json`, `trade.json`,
`citizens.json`, `districts.json`, `disasters.json`. A builder that adds one should document it here first.

## What `pipeline check` enforces

Besides each file's shape: world.json `states` are the 14 regions above with 2-digit `fips`, `counties` geoids are
rayon ids, a cell has a rayon exactly when `owner >= 0`, `pct` is 0 on water, river ranks are whole numbers; every
City's `id` is a world.json rayon, `counties` is `[id]`, `states` is one region, `footprint` lies in its own rayon and
the capital is Bakı; lens values are null outside Azerbaijan; one growth window ending at nation.json `year`, with a
rate for every region and the nation. The data-quality report adds: Σ density × hex area against the Cities'
population (within 5%; today 97.9%), rayons without hexes, the Cities' populations against nation.json's, and zero
yields that the source does not explain.

## Browser module boundaries (web/js)

* `world.js`: `prepareWorld(world, cities, extras) → w` with `w.grid`, `w.raw`, `w.stateColor[]`, `w.cityByCell: Map<cell, city>`;
  `applyLens(w, lens, band = null)` sets `w.colors`/`w.rgb`; exports `WATER = -1`, `FOREIGN = -2`.
* `camera.js`: `Camera` with `fit()`, `toScreen()`, `toWorld()`, `zoomAt()`, `panBy()`, `centerOn()`, `flyTo(x, y, scale, ms)`,
  `step(dt) → bool stillMoving`, `view()`.
* `render/*`: map drawing and banners. `main.js` owns input, state and wiring. `ui/*` owns DOM panels.
* The `state` object (owned by `main.js`, read by `render/*`): `cities`, `lens` (a lenses.json lens or null = terrain),
  `band` (`[t0, t1]` in normalised lens units 0..1, or null: cells outside are dimmed, see `applyLens`), `hoverCell`,
  `selectedCity` (a city object or null), `selectedState` (a region index, abbr, fips or `{index|abbr|fips}`, or null;
  resolved with `world.js` `stateIndex(w, ref)`), `showResources`.
* `render/snapshot.js`: `renderToCanvas(target, cam, w, state, nation, opts) → {cam, hits}` draws a full frame off-screen
  (share images, OG cards) without touching the on-screen cache. `target` is a canvas, OffscreenCanvas or 2D context;
  `opts`: `banners = true`, `overlay = true`, `dpr = 1`, `fit = "contain"|"cover"|"same"`, or an explicit `scale`, `x`, `y`.

## Browser extension API (window.__app; main.js "extension API", app/api.js)

Extensions live in `web/js/ext/<name>/index.js` and export `install(app)`; `ext/index.js` loads `cityView`, `advisors` and
`layers`. The API:

**Data.**
* `app.data.<name>`: the core files (`world`, `cities`, `states`, `nation`, `lenses`, `resources`, `sources`) are loaded
  before anything runs; `world`, `cities` and `nation` are required, the others are `null` when missing.
* `app.loadData(name) → Promise<data | null>`: loads `data/<name>.json` once (cached promise) and sets `app.data[name]`;
  `null` when missing (404) or invalid. Emits `"data"` `{name, data}` when it arrives. `infrastructure`, `military`,
  `wonders` and `trade` are requested right after the first frame; the others only when something calls `loadData`.
  `app.loadCounties()` = `app.loadData("counties")`.

**Static map layers** (art that belongs in the cached map, drawn once per cache render):

```js
const off = app.registerStaticLayer({
  id: "roads",                 // unique; registering the same id again replaces the layer
  z: 55,                       // where it draws among the built-in steps (app.layerZ / render/map.js Z)
  draw(ctx, vp, w, o) {},      // required. ctx starts in world map units (saved/restored around the call)
  visible() { return on; },    // optional; false = not drawn, not hit-tested (part of the cache key)
  sig() { return "v1"; },      // optional; any string that changes when the art must re-render (cache key)
  minRpx: 6, maxRpx: Infinity, // optional zoom range in hex radius css px (drawn when minRpx <= Rpx < maxRpx)
  hit(x, y, Rpx) { return item | null; },       // optional hover / click test, pointer in map units
  tooltip(item) { return "<b>html</b>" | {text: "plain"} | null; },  // optional; a string is HTML: escape data yourself
  click(item, ev) { return true; },             // optional; true consumes the click (see below)
  warm(ctx, vp, w, o) {},      // optional; paint sprites for vp's zoom in idle time (stamps may land anywhere)
  snapshot: true,              // default true: drawn into share images too
});
off();   // or app.unregisterStaticLayer("roads" | layer)
```

* `o` = `{Rpx, s, dpr, lod, lens, selectedCity, showResources, snapshot, app, cells, range: {r0, r1, c0, c1},
  world(), screen(), toScreen(x, y) → [css px]}`. `cells` are the visible cell indices; `o.screen()` switches ctx to
  screen css px of the cache canvas (use `o.toScreen`), `o.world()` back. Use sprites (`render/art/sprites.js`
  getSprite/drawSprite) for anything richer than a few paths.
* Built-in z steps: `WATER 10`, `LAND 20` (land tiles), `GRID 30`, `GLYPHS 40` (terrain), `RIVERS_BORDERS 50`, `CITIES 60`
  (city tiles), `FOG 70` (edge mist), `RESOURCES 80` (screen-space icons), `LABELS 90` (region names). A layer with z
  between two steps draws after the lower one; equal to a step = right after it.
* The cache key includes every layer's id, `visible()` and `sig()`, so toggling or restyling re-renders the cache and
  nothing else does. Errors in `draw`/`hit`/`sig`/... are logged once per layer and the layer is skipped.
* **Performance**: nothing may animate continuously (an idle map draws no frames); keep each layer under ~3 ms per cache
  render at typical zooms; precompute geometry once (not per draw); cull to `vp`.
* `app.staticLayers()` lists the registered layers; `app.hitLayer(mx, my)` (screen css px) → `{layer: id, item} | null`.

**Hover and click.** The hover tooltip asks the layers (highest z first, only those drawn at the current zoom) after the
city banners: the first non-null `hit()` wins and its `tooltip(item)` is shown (the cell tooltip otherwise). The
`"hover"` event payload is `{cell, city, resource, x, y, layer, item}` (`layer` = id or null). A click builds
`ev = {cell, city, resource, state, x, y, pointerType, layer, item}`; outside a mode the layer's `click(item, ev)` goes
first (true consumes it), then the `"mapclick"` handlers, then the default (select City or region). While a mode is
active (City View, advisors) the `"mapclick"` handlers go first and the layer's `click` only after them.

**Map toggles.** `app.ui.addMapToggle({id, label, icon, get() → bool, set(on), title?, default?}) → remove()`: a switch
in the "Map" menu of the lens dock. `set` is yours (flip the state your layer's `visible()` reads); main redraws. The
hash key `layers` lists the switches that are on (`layers=none` for none) and is written only while some switch differs
from its default. `app.ui.mapToggles()` → `[{id, label, on}]`; `app.ui.setMapToggle(id, on) → bool` switches one from
code exactly as the menu would.

**URL.** Core keys: `lens`, `city` (a City id, e.g. `city=agdam`), `state`, `at`, plus extension keys (`advisor`,
`layers`, ...).
* `#state=` accepts an economic region's number (`5`, `05`), its code (`QR`, `qr`) or its name (`Qarabağ`); a link keeps
  the form it was opened with.
* `at=x,y,z`: `x`, `y` = the map point at the centre of the screen (rounded), and `z` = **log2(camera scale ÷ home-fit
  scale)**, the zoom relative to the "whole country fits" view: `0` = home framing, `1` = twice as close, negative =
  zoomed out past it. Convert with `scale = fitScale × 2^z`. `at` is written only once the camera has moved.
* Lens, selection and mode changes push a history entry (Back undoes them); camera moves replace the current one.
  `app.hash.flush()` writes immediately (Share calls it before copying).

**Lenses in the legend.** Ticks print numbers only (plus short units: %, ₼, min, /km²); a longer `unit` is printed once
under the ticks, so keep `unit` a plain phrase ("doctors per 10,000 people"). `lens.note` is always shown in the legend.
