// City View data model: everything the city screen and its map layer show, derived from cities.json,
// nation.json, lenses.json and world.json. Pure functions over app.data / app.w (no DOM).

// Land-use groups shown as a hex's "tile yield" (world.json pct keys → group). Cover ids give the map colour.
export const LAND = [
  { key: "built", label: "Built-up", icon: "l-developed", cover: 9, keys: ["developed"] },
  { key: "farm", label: "Farmland", icon: "l-farmland", cover: 7, keys: ["crop", "pasture"] },
  { key: "forest", label: "Forest", icon: "l-forest", cover: 3, keys: ["forest"] },
  { key: "open", label: "Open land", icon: null, cover: 4, keys: ["grass", "shrub", "wetland"] },
];

// The Land section's mix: world.json pct keys with their map cover ids (as world.js blends them). What the pct keys
// leave out of a hex's land (bare ground, rock, snow) is shown as one more row.
const MIX = [
  { key: "forest", label: "Forest", cover: 3 },
  { key: "crop", label: "Cropland", cover: 7 },
  { key: "grass", label: "Grassland", cover: 5 },
  { key: "shrub", label: "Scrub", cover: 4 },
  { key: "wetland", label: "Wetland", cover: 8 },
  { key: "developed", label: "Built-up", cover: 9 },
];

const HEX_AREA = (R) => (3 * Math.sqrt(3) / 2) * R * R; // area of a hex of radius R

function landOf(w, cell) {
  if (!w.pct) return null;
  let best = null, tot = 0;
  for (const g of LAND) {
    const v = g.keys.reduce((a, k) => a + (w.pct[k]?.[cell] || 0), 0);
    tot += v;
    if (!best || v > best.share) best = { ...g, share: v };
  }
  if (!best || tot <= 0) return null;
  return { ...best, share: best.share / 100 };
}

/** Land-cover shares (0..1) over the City's hexes with land data, largest first: [{key, label, share, rgb}]. */
function landMix(w, cells) {
  const land = w.pct ? cells.filter((c) => w.cover[c] > 0) : [];
  if (!land.length) return [];
  const rows = MIX.map((g) => ({
    key: g.key, label: g.label, rgb: w.coverRGB?.[g.cover] || null,
    share: land.reduce((a, c) => a + (w.pct[g.key]?.[c] || 0), 0) / land.length / 100,
  }));
  const rest = 1 - rows.reduce((a, r) => a + r.share, 0);
  rows.push({ key: "bare", label: "Bare ground, rock & snow", rgb: w.coverRGB?.[10] || null, share: Math.max(0, rest) });
  return rows.filter((r) => r.share >= 0.005).sort((a, b) => b.share - a.share);
}

/**
 * Everything the City View shows for one city.
 * Per footprint hex: estimated residents (lens "density", the City's own density, × hex area: an estimate, not a
 * count; every hex of a City gets the same density) and the dominant land-use group with its share of the hex's land.
 */
export function buildModel(app, city) {
  const { w } = app;
  const { nation, lenses } = app.data;
  const grid = w.grid;
  const owner = w.raw.owner;
  const stateIdx = city.cell != null ? owner[city.cell] : -1;
  const stateRGB = w.stateColor[stateIdx] || [201, 164, 92];
  const lens = (id) => lenses?.lenses?.find((l) => l.id === id);

  const footprint = (Array.isArray(city.footprint) && city.footprint.length ? city.footprint : [city.cell])
    .filter((c) => c != null && c >= 0);
  const mask = new Set(footprint);

  // Per-hex tile yields.
  const density = lens("density");
  const area = HEX_AREA(grid.R / (w.raw.units_per_km || 1)); // km² of one hex
  const tiles = footprint.map((cell) => {
    const d = density?.values?.[cell];
    return {
      cell, x: grid.cx(cell), y: grid.cy(cell),
      residents: Number.isFinite(d) ? d * area : null,
      land: landOf(w, cell),
      isCity: cell === city.cell,
    };
  });

  // Earthquakes lens (USGS): the value at the City's own hex (its banner's) and the most at any of its hexes.
  const quake = lens("earthquakes");
  const qv = footprint.map((c) => quake?.values?.[c]).filter(Number.isFinite);
  const quakes = qv.length ? { lens: quake, centre: quake.values[city.cell] ?? null, max: Math.max(...qv) } : null;

  // Bounding box of the footprint (world units).
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const c of footprint) {
    const x = grid.cx(c), y = grid.cy(c);
    x0 = Math.min(x0, x - grid.R); x1 = Math.max(x1, x + grid.R);
    y0 = Math.min(y0, y - grid.R); y1 = Math.max(y1, y + grid.R);
  }

  const peers = (city.peers || []).map((id) => app.cityById.get(id)).filter(Boolean);
  const states = (city.states || []).map((abbr) => {
    const i = w.raw.states.findIndex((s) => s.abbr === abbr);
    return { abbr, index: i, name: i >= 0 ? (app.data.states?.[i]?.name || w.raw.states[i].name) : abbr };
  });

  return {
    city, nation, hexArea: area, stateRGB, states, footprint, mask, tiles,
    land: landMix(w, footprint), quakes,
    bbox: Number.isFinite(x0) ? { x0, y0, x1, y1 } : null,
    peers,
  };
}

/** How many cities have a non-null rank for this key (the "of N"). */
export function rankCount(cities, key) {
  let n = 0;
  for (const c of cities) if (c.ranks?.[key] != null) n++;
  return n;
}
