// The city screen: a docked dashboard (a bottom sheet on phones) with the header, Overview (area, yields, living
// standards), Land (land cover of the City's hexes, earthquakes) and Peers. Plain HTML strings;
// render(el, model, handlers) fills `el`.
import { dollars, esc, int, pct } from "../../format.js";
import { money, popShort, yieldValue } from "./fmt.js";
import { icon, glyph } from "../../ui/icon.js";
import { css } from "../../color.js";
import { isCapital } from "../../world.js";
import { meter, bar } from "./charts.js";
import { rankCount } from "./model.js";

const TABS = [
  ["overview", "Overview", "pop"],
  ["land", "Land", "terrain"],
  ["peers", "Peers", "layers"],
];

const signed = (g, d = 1) => (g == null ? "–" : `${g >= 0 ? "+" : "−"}${Math.abs(g * 100).toFixed(d)}%`);
const rankCache = new WeakMap();
function countOf(cities, key) {
  let m = rankCache.get(cities);
  if (!m) rankCache.set(cities, (m = new Map()));
  if (!m.has(key)) m.set(key, rankCount(cities, key));
  return m.get(key);
}

function rankBadge(rank, of, label, tip) {
  if (rank == null) return "";
  const tier = rank <= 10 ? "gold" : rank <= 25 ? "silver" : "bronze";
  return `<div class="cv-rank ${tier}" title="${esc(tip || `${label}: #${rank} of ${of} Cities (1 = highest)`)}">
    <span class="cv-medal">#${rank}</span><span class="cv-rank-l">${esc(label)}</span></div>`;
}

// --- header --------------------------------------------------------------------------------------------------------
function header(m) {
  const c = m.city, n = m.nation.nation;
  const cities = m.cityList;
  const col = css(m.stateRGB);
  const chips = m.states.map((s) => (s.index >= 0
    ? `<button class="chip" data-state="${s.index}" title="Open ${esc(s.name)}">${esc(s.abbr)}</button>`
    : `<span class="chip">${esc(s.abbr)}</span>`)).join("");
  const g = Number.isFinite(c.growth) ? c.growth : null;
  const yrs = Array.isArray(c.growth_years) ? c.growth_years : null;
  const since = yrs ? ` <small>since ${yrs[0]}</small>` : "";
  const growth = g == null
    ? `<span class="cv-growth" title="No population change is published for this City">–${since}</span>`
    : `<span class="cv-growth ${g >= 0 ? "good" : "bad"}" title="2019 census to 1 January 2026 (State Statistical Committee). Azerbaijan: ${signed(n.growth)}">${g >= 0 ? "▲" : "▼"} ${Math.abs(g * 100).toFixed(1)}%${since}</span>`;
  const r = c.ranks || {};
  const N = (k) => countOf(cities, k);
  return `
  <div class="sheet-grip cv-grip" aria-hidden="true"></div>
  <header class="cv-head" style="--sc:${col}">
    <div class="cv-ribbon" aria-hidden="true"></div>
    <button class="icon-btn cv-close" data-close aria-label="Close the City View (Esc)" title="Back to the map (Esc)">${icon("close", "✕", { size: 13 })}</button>
    <div class="cv-kind">City View</div>
    <div class="cv-title">
      <div class="cv-crest" aria-hidden="true"><span>${esc(popShort(c.population))}</span></div>
      <div class="cv-tt">
        <h2 class="cv-name" tabindex="-1">${isCapital(c) ? `<span class="cv-cap" title="National capital">★</span> ` : ""}${esc(c.name)}</h2>
        <div class="cv-full">${esc(c.full || "")}</div>
        ${chips ? `<div class="chips">${chips}</div>` : ""}
      </div>
    </div>
    <div class="cv-headline">
      <div class="cv-big"><span class="lbl">${icon("pop", "👥", { size: 13 })} Population</span><b>${int(c.population)}</b>${growth}</div>
      ${rankBadge(r.population, N("population"), "Population")}
      ${rankBadge(r.growth, N("growth"), "Growth", `Growth: #${r.growth} of ${N("growth")} Cities (1 = fastest growing)`)}
    </div>
    ${c.note ? `<p class="cv-note">${esc(c.note)}</p>` : ""}
  </header>
  <nav class="cv-tabs" aria-label="City View sections">
    ${TABS.map(([id, label, ic]) => `<button type="button" data-tab="${id}">${icon(ic, "•", { size: 14 })}<span>${label}</span></button>`).join("")}
  </nav>`;
}

// --- overview ------------------------------------------------------------------------------------------------------
function overview(m) {
  const c = m.city, nat = m.nation, n = nat.nation;
  const r = c.ranks || {};
  const cities = m.cityList;
  const yields = nat.yields.map((y) => {
    const v = c.yields?.[y.key];
    const rk = r[y.key];
    return `<div class="cv-yield" style="--yc:${esc(y.color)}" title="${esc(y.label)}: ${esc(y.description || "")}">
      <div class="ico">${glyph(y, 20)}</div><div class="val">${yieldValue(y, v)}</div>
      <div class="lbl">${esc(y.key === "gold" ? "Income" : y.label)}</div>
      ${rk != null ? `<div class="rk">#${rk} <small>of ${countOf(cities, y.key)}</small></div>` : ""}</div>`;
  }).join("");
  const row = (ic, fb, label, v, az, fmt, better) => `
    <div class="cv-stat">
      <div class="cv-stat-top"><span class="sl">${icon(ic, fb, { size: 14 })}${esc(label)}</span>
        <span class="sv"><b>${v == null ? "–" : fmt(v)}</b>${az != null ? `<small>AZ ${fmt(az)}</small>` : ""}</span></div>
      ${meter(v, az, Math.max(v || 0, az || 0) * 1.35, better)}
    </div>`;
  const dens = c.area_km2 > 0 ? c.population / c.area_km2 : null;
  const hexes = m.footprint.length;
  return `
  <section class="cv-sec" id="cv-overview" data-sec="overview" aria-labelledby="cv-h-overview">
    <h3 id="cv-h-overview">${icon("pop", "👥", { size: 15 })}Overview</h3>
    <div class="cv-facts">
      <div><span class="lbl">Area</span><b>${c.area_km2 != null ? `${int(c.area_km2)} km²` : "–"}</b><small>${hexes} hex${hexes === 1 ? "" : "es"} on the map</small></div>
      <div><span class="lbl">Density</span><b>${dens != null ? int(dens) : "–"}</b><small>people per km²</small></div>
    </div>
    <h4 class="cv-h4">Yields <span class="muted">rank among the Cities with a figure</span></h4>
    <div class="cv-yields">${yields}</div>
    <h4 class="cv-h4">Living standards <span class="muted">tick = Azerbaijan</span></h4>
    <div class="cv-stats">
      ${row("l-wage", "💼", "Average wage / month", c.wage, n.wage, dollars, "high")}
      ${row("l-income", "💵", "Income per person / year", c.income_pc, n.income_pc, dollars, "high")}
      ${row("l-doctors", "🩺", "Doctors per 10,000", c.doctors_per_10k, n.doctors_per_10k, (x) => x.toFixed(1), "high")}
      ${row("unemployment", "😐", "Unemployment", c.unemployment, n.unemployment, (x) => pct(x), "low")}
    </div>
  </section>`;
}

// --- land ----------------------------------------------------------------------------------------------------------
function land(m) {
  const mix = m.land;
  const q = m.quakes;
  const n = m.footprint.length;
  const swatch = (x) => (x.rgb ? css(x.rgb) : "var(--ink-dim)");
  return `
  <section class="cv-sec" id="cv-land" data-sec="land" aria-labelledby="cv-h-land">
    <h3 id="cv-h-land">${icon("terrain", "⛰️", { size: 15 })}Land</h3>
    ${mix.length ? `<p class="cv-lead">Land cover across the City's ${n} hex${n === 1 ? "" : "es"}.</p>
    <div class="cv-mix">${mix.map((x) => `<i style="width:${(x.share * 100).toFixed(1)}%;background:${swatch(x)}" title="${esc(x.label)}: ${pct(x.share, 0)}"></i>`).join("")}</div>
    <div class="cv-tl">${mix.map((x) => `<span class="cv-tl-i"><i style="background:${swatch(x)}"></i>${esc(x.label)} <small>${pct(x.share, 0)}</small></span>`).join("")}</div>`
    : `<p class="muted cv-note">No land-cover data for this City.</p>`}
    ${q ? `<h4 class="cv-h4">${esc(q.lens.name)}</h4>
    <p class="cv-lead">${esc(q.lens.unit)}: <b>${int(q.centre)}</b> around the City's centre${q.max > q.centre ? `, up to <b>${int(q.max)}</b> elsewhere in the City` : ""}.</p>
    ${q.lens.note ? `<p class="cv-note">${esc(q.lens.note)}</p>` : ""}` : ""}
    <p class="cv-note">On the map each hex of the City shows <b>≈ residents</b> (the City's density × the hex's area, about
      ${int(m.hexArea)} km²; every hex gets the same density) and its <b>main land use</b> (share of the hex's land).</p>
  </section>`;
}

// --- peers ---------------------------------------------------------------------------------------------------------
const PEER_COLS = [
  ["People", "Population on 1 January 2026", (c) => c.population, (v) => popShort(v)],
  ["Growth", "Population change since the 2019 census", (c) => (Number.isFinite(c.growth) ? c.growth : null), (v) => signed(v)],
  ["Income", "Income per person / year", (c) => c.income_pc, money],
  ["Wage", "Average wage / month", (c) => c.wage, dollars],
  ["Jobless", "Unemployment", (c) => c.unemployment, (v) => pct(v)],
];

function peersTable(m) {
  const rows = [m.city, ...m.peers];
  const max = PEER_COLS.map(([, , f]) => Math.max(...rows.map((c) => Math.abs(f(c) ?? 0))) || 1);
  return `<div class="cv-cmp" role="table" aria-label="${esc(m.city.name)} and its peers">
    <div class="cv-cmp-r cv-cmp-h" role="row"><span role="columnheader">City</span>${PEER_COLS.map(([l, tip]) => `<span role="columnheader" title="${esc(tip)}">${esc(l)}</span>`).join("")}</div>
    ${rows.map((c, k) => `<div class="cv-cmp-r${k === 0 ? " me" : ""}" role="row">
      <span role="cell">${k === 0 ? `<b class="cv-cmp-n">${esc(c.name)}</b>` : `<button type="button" class="cv-cmp-n" data-peer="${esc(c.id)}" title="Open ${esc(c.full || c.name)} in the City View">${esc(c.name)}</button>`}<small>${esc((c.states || []).join("–"))}</small></span>
      ${PEER_COLS.map(([, , f, fmt], j) => {
        const v = f(c);
        const col = v != null && v < 0 ? "#f08a6a" : k === 0 ? "#ecd08e" : "#8fa6bd";
        return `<span role="cell"><em>${v == null ? "–" : esc(fmt(v))}</em>${bar(v == null ? 0 : Math.abs(v) / max[j], col)}</span>`;
      }).join("")}
    </div>`).join("")}
  </div>`;
}

function peers(m) {
  return `
  <section class="cv-sec" id="cv-peers" data-sec="peers" aria-labelledby="cv-h-peers">
    <h3 id="cv-h-peers">${icon("layers", "⚖️", { size: 15 })}Peers</h3>
    <p class="cv-lead">The ${m.peers.length} Cities closest in population. Click one to open it.</p>
    <div data-compare>${peersTable(m)}</div>
  </section>`;
}

function footer(m) {
  return `<div class="cv-foot">Sources: ${esc(m.nation.vintage)}; land cover: ESA WorldCover 2021; earthquakes: USGS.
    Ranks are among the ${m.cityList.length} Cities on the map. A dash means no figure is published for this City.
    <a href="#" data-pedia>Almanac ›</a></div>`;
}

/** Scrolls the dock to a section (its tab id, e.g. "land"). */
export function goToSection(el, id) {
  const sec = el?.querySelector(`[data-sec="${id}"]`);
  if (!sec) return false;
  const nav = el.querySelector(".cv-tabs");
  el.scrollTop = Math.max(0, sec.offsetTop - (nav?.offsetHeight || 0) - 4);
  el.onscroll?.(); // the tab spy (a scroll event is not always sent for a programmatic jump)
  return true;
}

/** Fill the dock. handlers: {onClose, onState(idx), onPeer(id), onPedia}. */
export function render(el, m, h) {
  el.classList.add("cv-dock");
  el.style.setProperty("--sc", css(m.stateRGB));
  el.innerHTML = header(m) + overview(m) + land(m) + peers(m) + footer(m);
  el.scrollTop = 0;

  el.querySelector("[data-close]").onclick = () => h.onClose();
  el.querySelectorAll("[data-state]").forEach((b) => (b.onclick = () => h.onState(+b.dataset.state)));
  el.querySelector("[data-pedia]").onclick = (e) => { e.preventDefault(); h.onPedia(); };
  el.querySelector("[data-compare]").addEventListener("click", (e) => {
    const b = e.target.closest("[data-peer]");
    if (b) h.onPeer(b.dataset.peer);
  });

  // Tabs scroll to their section; the active tab follows the scroll position.
  const nav = el.querySelector(".cv-tabs");
  const tabs = [...el.querySelectorAll("[data-tab]")];
  const secs = tabs.map((t) => el.querySelector(`[data-sec="${t.dataset.tab}"]`));
  tabs.forEach((t, k) => (t.onclick = () => {
    const top = secs[k].offsetTop - nav.offsetHeight - 4;
    el.scrollTo({ top, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  }));
  const spy = () => {
    const y = el.scrollTop + nav.offsetHeight + 24;
    let k = 0;
    secs.forEach((s, j) => { if (s.offsetTop <= y) k = j; });
    if (el.scrollTop + el.clientHeight >= el.scrollHeight - 4) k = secs.length - 1;
    tabs.forEach((t, j) => t.classList.toggle("on", j === k));
  };
  el.onscroll = spy;
  spy();
}
