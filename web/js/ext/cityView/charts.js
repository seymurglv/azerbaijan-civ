// Small inline bars for the city screen (no libraries). All return HTML strings.

/**
 * A comparison meter: the city's value as a bar on a 0..max scale, with a tick at Azerbaijan's value.
 * better: "high" | "low" | null decides the bar colour against Azerbaijan's value.
 */
export function meter(v, az, max, better = null) {
  if (v == null || !(max > 0)) return `<div class="cv-meter"><i style="width:0"></i></div>`;
  const f = Math.max(0, Math.min(1, v / max));
  const u = az != null ? Math.max(0, Math.min(1, az / max)) : null;
  let cls = "";
  if (better && az != null && Math.abs(v / az - 1) >= 0.03) cls = (better === "high" ? v > az : v < az) ? "good" : "bad";
  return `<div class="cv-meter ${cls}"><i style="width:${(f * 100).toFixed(1)}%"></i>${
    u != null ? `<b class="az" style="left:${(u * 100).toFixed(1)}%" title="Azerbaijan"></b>` : ""}</div>`;
}

/** A thin horizontal bar (0..1) in a colour. */
export function bar(frac, color) {
  const f = Math.max(0, Math.min(1, frac || 0));
  return `<div class="cv-bar"><i style="width:${(f * 100).toFixed(1)}%;background:${color}"></i></div>`;
}
