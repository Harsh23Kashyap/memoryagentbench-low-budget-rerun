import type { Gap, Window } from "./data";

const NS = "http://www.w3.org/2000/svg";

function el<K extends keyof SVGElementTagNameMap>(tag: K, attrs: Record<string, string | number>, parent?: Element): SVGElementTagNameMap[K] {
  const node = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
  parent?.appendChild(node);
  return node;
}

export const pts = (x: number): string => (x * 100).toFixed(1);
export const signed = (x: number): string => (x >= 0 ? "+" : "") + pts(x);

export interface Row { label: string; sub: string; gap: Gap; paper?: number }

// Dot-and-interval chart of paired gaps in points, one row per estimate, zero and the equivalence margin drawn behind.
// Under 480 px the labels move above each interval, so the chart fits the phone column without scrolling.
const drawn = new WeakMap<HTMLElement, boolean>();
export function intervalChart(host: HTMLElement, rows: Row[], domain: [number, number], ticks: number[], margin: number, title: string, compactRowH = 48): void {
  const avail = Math.round(host.clientWidth);
  const compact = avail > 0 && avail < 480;
  const W = compact ? Math.max(280, avail) : 560, left = compact ? 8 : 176, right = compact ? 48 : 56, top = 8;
  const rowH = compact ? compactRowH : 52, axisH = 32;
  const H = top + rows.length * rowH + axisH;
  if (!drawn.has(host)) {
    let last = compact, t = 0;
    new ResizeObserver(() => {
      const now = host.clientWidth > 0 && host.clientWidth < 480;
      if (now === last && !now) return;
      last = now;
      clearTimeout(t);
      t = window.setTimeout(() => intervalChart(host, rows, domain, ticks, margin, title, compactRowH), 120);
    }).observe(host);
  }
  drawn.set(host, compact);
  host.classList.toggle("chart__plot--compact", compact);
  const x = (v: number) => left + ((v * 100 - domain[0]) / (domain[1] - domain[0])) * (W - left - right);
  host.textContent = "";
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": title }, host);
  el("rect", { class: "c-band", x: x(-margin), y: top, width: x(margin) - x(-margin), height: rows.length * rowH }, svg);
  for (const t of ticks) {
    el("line", { class: t === 0 ? "c-zero" : "c-grid", x1: x(t / 100), x2: x(t / 100), y1: top, y2: top + rows.length * rowH }, svg);
    const tx = el("text", { class: "c-text", x: x(t / 100), y: H - 8, "text-anchor": "middle" }, svg);
    tx.textContent = t > 0 ? `+${t}` : String(t);
  }
  rows.forEach((r, i) => {
    const cy = compact ? top + i * rowH + rowH - 17 : top + i * rowH + rowH / 2;
    const g = el("g", {}, svg);
    const tip = el("title", {}, g);
    tip.textContent = `${r.label}, ${r.sub}: ${signed(r.gap.point)} points, 95% interval ${signed(r.gap.ci95[0])} to ${signed(r.gap.ci95[1])}`;
    const name = el("text", { class: "c-label", x: 0, y: compact ? cy - 14 : cy - 2 }, g);
    name.textContent = r.label;
    const sub = compact ? el("tspan", { class: "c-text" }, name) : el("text", { class: "c-text", x: 0, y: cy + 16 }, g);
    sub.textContent = compact ? `, ${r.sub}${r.paper !== undefined ? `, paper ${signed(r.paper)}` : ""}` : r.sub;
    el("line", { class: "c-ci", x1: x(r.gap.ci95[0]), x2: x(r.gap.ci95[1]), y1: cy, y2: cy }, g);
    el("circle", { class: "c-dot", cx: x(r.gap.point), cy, r: 6 }, g);
    // A label that would start just left of the zero line is moved past it, so the line never cuts its minus sign.
    let vx = x(r.gap.ci95[1]) + 8;
    if (r.gap.ci95[1] < 0 && vx > x(0) - 40 && vx < x(0) + 6) vx = x(0) + 6;
    const val = el("text", { class: "c-value", x: vx, y: cy + 4 }, g);
    val.textContent = signed(r.gap.point);
    if (r.paper !== undefined) {
      const px = x(r.paper), py = compact ? cy : cy - 14;
      el("path", { class: "c-paper", d: `M${px} ${py - 6} L${px + 6} ${py} L${px} ${py + 6} L${px - 6} ${py} Z` }, g);
      if (!compact) el("text", { class: "c-text", x: px + 10, y: py + 4 }, g).textContent = `paper ${signed(r.paper)}`;
    }
  });
  host.setAttribute("aria-busy", "false");
}

// One agent's 4,096-token window: a tick per visible example, gold-label examples tall, the nearest example ringed.
export function strip(host: HTMLElement, w: Window, arm: "lc" | "bm25"): void {
  const width = Math.max(240, Math.round(host.clientWidth || 600));
  const H = 40, pad = 8, base = 32;
  const n = Math.max(2, w.n_examples);
  const x = (i: number) => pad + (i / (n - 1)) * (width - 2 * pad);
  host.textContent = "";
  const svg = el("svg", { viewBox: `0 0 ${width} ${H}`, "aria-hidden": "true", focusable: "false" }, host);
  el("line", { class: `s-base s-base--${arm === "lc" ? "lc" : "bm"}`, x1: pad, x2: width - pad, y1: base + 1, y2: base + 1 }, svg);
  const gold = new Set(w.gold_pos);
  for (let i = 0; i < w.n_examples; i++) {
    if (gold.has(i)) continue;
    el("line", { class: "s-tick", x1: x(i), x2: x(i), y1: base - 8, y2: base }, svg);
  }
  for (const i of w.gold_pos) el("line", { class: "s-gold", x1: x(i), x2: x(i), y1: base - 22, y2: base }, svg);
  el("circle", { class: `s-near${w.match ? " is-match" : ""}`, cx: x(w.nearest.pos), cy: 6, r: 5 }, svg);
}

export function legendItems(): string {
  return `<li><svg width="12" height="24" viewBox="0 0 12 24" aria-hidden="true"><line x1="6" x2="6" y1="2" y2="22" stroke="currentColor" stroke-width="2"/></svg>Example with the gold label</li>
<li><svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><circle cx="6" cy="6" r="4.5" fill="none" stroke="currentColor" stroke-width="2"/></svg>Most similar example, ringed; filled when it carries the gold label</li>
<li><svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><line x1="6" x2="6" y1="3" y2="11" stroke="currentColor" stroke-width="1"/></svg>Any other visible example</li>`;
}
