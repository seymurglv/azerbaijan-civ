// The Explorer's data model: two "levels" (economic regions, Cities) of rows with typed fields, plus the links
// between rows and the hex map (row → highlight, cell → row). Built once from app.data.
//
//   level = {id, label, noun, rows: [row], fields: [field], field(key), value(row, key),
//            highlight(rows, opts) → app.state.highlight, rowAtCell(cell) → row | null, focus(row), byKey: Map}
//   row   = {key, name, sub, note, level, ref, v: {fieldKey: value}}
//   field = {key, label, format, unit, higher_is, source, description, lens?, group, derived?}
import { ratio } from "./util.js";

// nation.json names the yields as the game does; these say what each one counts.
const YIELD_NAME = {
  food: "agricultural output", production: "industrial output", gold: "population income", science: "R&D spending", culture: "museum and theatre visitors",
};
// Money yields also come per resident, except Gold: Gold per resident is the income per person column.
const perResident = (y) => y.unit === "usd" && y.key !== "gold";

export function buildData(app) {
  const { cities = [], states = [], nation = {}, sources = [] } = app.data;
  const owner = app.w.raw.owner;
  const n = app.w.grid.size;

  // --- cell indexes ---------------------------------------------------------------------------------------------
  const regionCells = new Map();
  for (let i = 0; i < n; i++) {
    const o = owner[i];
    if (!(o >= 0)) continue;
    if (!regionCells.has(o)) regionCells.set(o, []);
    regionCells.get(o).push(i);
  }
  // cell → City: a City's footprint is its rayon's hexes.
  const cellCity = new Map();
  for (const c of cities) for (const cell of c.footprint || [c.cell]) cellCity.set(cell, c);

  const srcById = new Map(sources.map((s) => [s.id, s]));
  const vintage = nation.vintage || "State Statistical Committee of Azerbaijan";
  const yields = nation.yields || [];

  // --- fields ---------------------------------------------------------------------------------------------------
  const F = (key, label, format, o = {}) => ({ key, label, format, unit: o.unit || null, higher_is: o.higher_is || "neutral", source: o.source || "", description: o.description || "", lens: o.lens || null, group: o.group || "Other", derived: !!o.derived });
  const fields = (isCity) => [
    F("population", "Population", "int", { unit: "people", source: "ssc_population", group: "People", lens: "density", description: "Residents on 1 January 2026 (State Statistical Committee, table 1.15)." }),
    F("growth", "Growth", "signed", { unit: "population change since the 2019 census", source: "ssc_population", group: "People", lens: "growth", description: "Residents on 1 January 2026 compared with the 2019 census (table 1.15)." }),
    ...(isCity ? [
      F("area_km2", "Area", "km2", { unit: "km²", source: "ssc_population", group: "People", description: "The rayon's official area (table 1.15)." }),
      F("density", "Density", "float", { unit: "people per km²", source: "ssc_population", group: "People", lens: "density", derived: true, description: "Residents on 1 January 2026 ÷ the rayon's official area." }),
    ] : []),
    F("employed", "Employed", "int", { unit: "people in work", source: "ssc_stats", group: "Work and income", description: "Employed people at the end of 2025 (State Statistical Committee, DT_AB_073)." }),
    F("unemployment", "Unemployment", "pct", { unit: "unemployment rate", higher_is: "bad", source: "ssc_stats", group: "Work and income", lens: "unemployment", description: "Unemployment rate, 2025 (State Statistical Committee, DT_AB_076)." }),
    F("wage", "Average wage", "usd", { unit: "₼ per month", higher_is: "good", source: "ssc_stats", group: "Work and income", lens: "wage", description: "Average monthly nominal wage of employees, 2025 (State Statistical Committee, DT_AB_080)." }),
    F("income_pc", "Income per person", "usd", { unit: "₼ per resident per year", higher_is: "good", source: "ssc_stats", group: "Work and income", lens: "income", description: "Income of the population, 2025 (DT_BA_362), ÷ residents on 1 January 2026: the Gold yield per resident." }),
    F("doctors_per_10k", "Doctors", "float", { unit: "per 10,000 people", higher_is: "good", source: "ssc_stats", group: "Health", lens: "doctors", description: "Physicians on 1 January 2026 (State Statistical Committee, DT_AF_045) per 10,000 residents. Doctors are counted where they work." }),
    ...yields.map((y) => F(`y_${y.key}`, YIELD_NAME[y.key] ? `${y.label} (${YIELD_NAME[y.key]})` : y.label, y.unit === "usd" ? "money" : "int", {
      unit: y.unit === "usd" ? "₼ per year" : "visitors per year", source: "ssc_stats", group: "Yields", description: y.description,
    })),
    ...yields.filter(perResident).map((y) => F(`y_${y.key}_pc`, `${y.label} per resident`, "usd", {
      unit: "₼ per resident per year", higher_is: "good", source: "ssc_stats", group: "Yields per resident", derived: true,
      description: `${y.label} (${YIELD_NAME[y.key] || y.label.toLowerCase()}) ÷ residents on 1 January 2026.`,
    })),
  ];

  const values = (o) => ({
    population: o.population ?? null,
    growth: o.growth ?? null,
    employed: o.employed ?? null,
    unemployment: o.unemployment ?? null,
    wage: o.wage ?? null,
    income_pc: o.income_pc ?? null,
    doctors_per_10k: o.doctors_per_10k ?? null,
    ...Object.fromEntries(yields.map((y) => [`y_${y.key}`, o.yields?.[y.key] ?? null])),
    ...Object.fromEntries(yields.filter(perResident).map((y) => [`y_${y.key}_pc`, ratio(o.yields?.[y.key], o.population)])),
  });

  // --- economic regions -----------------------------------------------------------------------------------------
  // states.json is in world.json's order, so a hex's owner index is its region's row.
  const regionRows = (Array.isArray(states) ? states : []).map((s, idx) => ({
    key: s.abbr, name: s.name, sub: null, note: s.note || null, level: "regions", ref: idx,
    v: { name: s.name, ...values(s) },
  }));
  const regions = makeLevel({
    id: "regions", label: "Economic regions", noun: "economic region",
    rows: regionRows,
    fields: [F("name", "Economic region", "text", { group: "Name" }), ...fields(false)],
    highlight: (rows) => ({ states: new Set(rows.map((r) => r.ref)) }),
    rowAtCell: (cell) => (owner[cell] >= 0 ? regionRows[owner[cell]] || null : null),
    focus: (row) => app.selectState(row.ref, { fly: true }),
    cellsOf: (row) => regionCells.get(row.ref) || [],
  });

  // --- Cities (the rayons and the cities that form their own rayon) ----------------------------------------------
  const regionName = new Map(regionRows.map((r) => [r.key, r.name]));
  const cityRows = cities.map((c) => {
    const region = regionName.get(c.states?.[0]) || null;
    return {
      key: c.id, name: c.name, sub: region, note: c.note || null, level: "cities", ref: c,
      v: { name: c.name, region, ...values(c), area_km2: c.area_km2 ?? null, density: ratio(c.population, c.area_km2) },
    };
  });
  const cityByRef = new Map(cityRows.map((r) => [r.ref, r]));
  const citiesLevel = makeLevel({
    id: "cities", label: "Cities", noun: "city",
    rows: cityRows,
    fields: [F("name", "City", "text", { group: "Name" }), F("region", "Economic region", "text", { group: "Name", description: "The economic region the City belongs to." }), ...fields(true)],
    highlight: (rows, o = {}) => {
      const cells = new Set();
      for (const r of rows) for (const c of r.ref.footprint || [r.ref.cell]) cells.add(c);
      return { cells, cities: rows.length <= (o.ringMax ?? 30) ? new Set(rows.map((r) => r.key)) : undefined };
    },
    rowAtCell: (cell) => { const c = cellCity.get(cell); return c ? cityByRef.get(c) : null; },
    focus: (row) => app.selectCity(row.ref, { fly: true }),
    cellsOf: (row) => row.ref.footprint || [row.ref.cell],
  });

  return {
    app, nation, vintage,
    levels: { regions, cities: citiesLevel },
    source: (id) => srcById.get(id) || null,
  };
}

function makeLevel(def) {
  const fieldByKey = new Map(def.fields.map((f) => [f.key, f]));
  const byKey = new Map(def.rows.map((r) => [r.key, r]));
  return {
    ...def,
    byKey,
    field: (k) => fieldByKey.get(k) || null,
    value: (row, k) => row.v[k] ?? null,
    numericFields: () => def.fields.filter((f) => f.format !== "text"),
  };
}

/** The highlight for a set of rows of one level, with defaults (gold outline, other land dimmed when asked). */
export function rowsHighlight(level, rows, opts = {}) {
  if (!level || !rows || !rows.length) return null;
  const one = rows.length === 1 ? rows[0] : null;
  const label = opts.label ?? (one ? `${one.name}${one.sub ? `, ${one.sub}` : ""}` : "");
  return { ...level.highlight(rows, opts), dimOthers: !!opts.dim, color: opts.color, label };
}
