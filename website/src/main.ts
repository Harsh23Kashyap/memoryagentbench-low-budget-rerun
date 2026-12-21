import "@fontsource-variable/epilogue/index.css";
import "@fontsource/spectral/latin-400.css";
import "@fontsource/spectral/latin-400-italic.css";
import "@fontsource/spectral/latin-500.css";
import "./base.css";
import "./style.css";
import { loadData, type StudyData } from "./data";
import { intervalChart, strip, type Row } from "./charts";
import { mountExplorer } from "./explorer";

const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const app = document.querySelector<HTMLElement>("#app")!;

function renderCharts(data: StudyData): void {
  const s = data.study, b = s.datasets.banking77, c = s.datasets.clinc150;
  const gapRows: Row[] = [
    { label: "Both datasets", sub: `${s.primary.n} questions`, gap: s.primary },
    { label: "BANKING77", sub: `${b.n} questions`, gap: { point: b.gap, ci95: b.ci95, n: b.n }, paper: s.primary.paper_table18_gap },
    { label: "CLINC150", sub: `${c.n} questions`, gap: { point: c.gap, ci95: c.ci95, n: c.n } },
  ];
  intervalChart(document.querySelector("#chart-gap")!, gapRows, [-10, 30], [-10, 0, 10, 20, 30], s.margin,
    "Gap, BM25 minus long context, in points with 95% intervals, for both datasets and each one; the paper's single-run gap is marked on BANKING77");
  const a1 = s.amendment_1, d = a1.datasets;
  const setRow = (label: string, k: string, paper?: number): Row =>
    ({ label, sub: `${d[k].n} questions`, gap: { point: d[k].gap, ci95: d[k].ci95, n: d[k].n }, paper });
  const ctx = s.reanalysis.new_300_contexts;
  const a1Rows: Row[] = [
    { label: "Three new sets", sub: `${a1.new.n} questions`, gap: a1.new },
    { label: "Three new sets", sub: `${ctx.contexts} contexts resampled`, gap: { point: ctx.point, ci95: ctx.ci95, n: a1.new.n } },
    setRow("NLU", "nlu"),
    setRow("TREC Coarse", "trec_coarse"),
    setRow("TREC Fine", "trec_fine"),
    setRow("BANKING77", "banking77", s.primary.paper_table18_gap),
    setRow("CLINC150", "clinc150"),
    { label: "All five, descriptive", sub: `${a1.primary.n} questions`, gap: a1.primary },
  ];
  intervalChart(document.querySelector("#chart-a1")!, a1Rows, [-20, 25], [-20, -10, 0, 10, 20], s.margin,
    "Amendment 1, gap BM25 minus long context in points with 95% intervals: the three new sets over questions and over contexts, each set, and the descriptive five-set pool; the paper's single-run gap is marked on BANKING77");
  const a2 = s.amendment_2;
  const a2Rows: Row[] = [
    { label: "Removal effect", sub: `${a2.removal.n} questions`, gap: a2.removal },
    { label: "Removal effect", sub: `${a2.removal_contexts.contexts} contexts resampled`, gap: a2.removal_contexts },
    { label: "Insertion effect", sub: `${a2.insertion.n} questions`, gap: a2.insertion },
    { label: "Insertion effect", sub: `${a2.insertion_contexts.contexts} contexts resampled`, gap: a2.insertion_contexts },
    // removal_total is stored as unedited minus nearest; flipped here so both rows read edited minus unedited.
    { label: "Nearest relabelled", sub: "minus unedited",
      gap: { point: -a2.removal_total.point, ci95: [-a2.removal_total.ci95[1], -a2.removal_total.ci95[0]], n: a2.removal_total.n } },
    { label: "Distant relabelled", sub: "minus unedited", gap: a2.far_remove_vs_original },
  ];
  intervalChart(document.querySelector("#chart-a2")!, a2Rows, [-25, 30], [-20, -10, 0, 10, 20, 30], s.margin,
    "Amendment 2, accuracy change in points with 95% intervals on the 99 held-out discordant questions: the removal effect and the insertion effect, each over questions and over the 3 contexts, then accuracy after the nearest and after the distant relabelling minus the unedited prompt", 76);
  const r = s.reanalysis, mp = a1.mechanism_pooled, mn = a1.mechanism_new;
  const mechRows: Row[] = [
    { label: "Only BM25", sub: `${r.heldout_only_bm25.n} held-out questions`, gap: r.heldout_only_bm25.gap },
    { label: "Only long context", sub: `${r.heldout_only_lc.n} held-out questions`, gap: r.heldout_only_lc.gap },
    { label: "Same status", sub: `${mn.nn_concordant_gap.n} held-out questions`, gap: mn.nn_concordant_gap },
    { label: "Same status", sub: `${mp.nn_concordant_gap.n}, all five sets`, gap: mp.nn_concordant_gap },
    { label: "Matched agent", sub: `${mn.nn_discordant_aligned_gap.n} held-out questions`, gap: mn.nn_discordant_aligned_gap },
    { label: "Matched agent", sub: `${r.heldout_aligned_contexts.contexts} contexts resampled`,
      gap: { point: r.heldout_aligned_contexts.point, ci95: r.heldout_aligned_contexts.ci95, n: mn.nn_discordant_aligned_gap.n } },
  ];
  intervalChart(document.querySelector("#chart-mech")!, mechRows, [-35, 30], [-30, -20, -10, 0, 10, 20, 30], s.margin,
    "Gap in points with 95% intervals by which window holds the gold-label nearest example: BM25 minus long context where only BM25 or only long context holds it on the held-out questions and where both share the status, held out and over all five sets; then the matched agent minus the other on the held-out discordant questions, over questions and over contexts", 76);
}

function renderHero(data: StudyData): void {
  const q = data.questions.find((x) => x.id === "banking77-66");
  if (!q) return;
  const draw = () => document.querySelectorAll<HTMLElement>(".hero [data-strip]").forEach((host) => {
    const arm = host.dataset.arm as "lc" | "bm25";
    strip(host, q[arm], arm);
  });
  draw();
  const frame = document.querySelector(".hero__window");
  let t = 0;
  if (frame) new ResizeObserver(() => { clearTimeout(t); t = window.setTimeout(draw, 120); }).observe(frame);
}

function chartsUnavailable(): void {
  document.querySelectorAll<HTMLElement>("[data-chart]").forEach((host) => {
    host.setAttribute("aria-busy", "false");
    host.innerHTML = '<p class="small">This chart draws from data.json, which did not load. The table beside it holds the same numbers.</p>';
  });
}

async function start(): Promise<void> {
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  try {
    const data = await loadData();
    renderCharts(data);
    renderHero(data);
    mountExplorer(app, data);
    app.hidden = false;
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = "Saved results loaded";
  } catch {
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorBox.hidden = false;
    chartsUnavailable();
  }
}

document.querySelector("#retry")!.addEventListener("click", () => void start());
// The 340 KB data file waits for the page load and the end of the hero entrance (or 1.8 s), so the hero's
// words paint before the download starts on slow links.
const begin = () => {
  const hero = document.querySelector(".hero");
  let done = false;
  const go = () => { if (done) return; done = true; observer.disconnect(); void start(); };
  const observer = new MutationObserver(() => { if (hero?.classList.contains("is-entered")) window.setTimeout(go, 100); });
  if (hero) observer.observe(hero, { attributes: true, attributeFilter: ["class"] });
  if (!hero || hero.classList.contains("is-entered")) window.setTimeout(go, 100);
  window.setTimeout(go, 1800);
};
if (document.readyState === "complete") begin(); else window.addEventListener("load", begin, { once: true });
