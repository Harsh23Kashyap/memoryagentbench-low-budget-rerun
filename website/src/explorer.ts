import type { Question, StudyData, Window } from "./data";
import { legendItems, strip } from "./charts";
import { downloadJson } from "./export";
import { Playback, reducedMotion } from "./playback";
import { readPrefs, writePrefs } from "./prefs";

const PREFS_KEY = "memoryagentbench-rerun:explorer";
const DATASETS = [["all", "Both datasets"], ["banking77", "BANKING77"], ["clinc150", "CLINC150"]] as const;
const GROUPS = [["all", "All"], ["only_bm25", "Only BM25"], ["only_lc", "Only long context"], ["both", "Both"], ["neither", "Neither"]] as const;
const GROUP_TEXT: Record<Question["group"], string> = {
  only_bm25: "only the BM25 chunk holds the match", only_lc: "only the long-context tail holds the match",
  both: "both windows hold the match", neither: "neither window holds the match",
};
const NAMES = { banking77: "BANKING77", clinc150: "CLINC150" } as const;
const ARMS = [["lc", "Long context, last 4,096 tokens"], ["bm25", "BM25 top-1 chunk"]] as const;
const ICON_PLAY = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 5a2 2 0 0 1 3.008-1.728l11.997 6.998a2 2 0 0 1 .003 3.458l-12 7A2 2 0 0 1 5 19z"/></svg>';
const ICON_PAUSE = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="14" y="3" width="5" height="18" rx="1"/><rect x="5" y="3" width="5" height="18" rx="1"/></svg>';
const ICON_DOWNLOAD = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 15V3"/><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/></svg>';
const ICON_PREV = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m15 18-6-6 6-6"/></svg>';
const ICON_NEXT = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 18 6-6-6-6"/></svg>';
const PAGE = 6;
const ICON_CHEV = '<svg class="chev" viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>';
const ICON_RESET = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/></svg>';

interface Prefs { dataset: string; group: string; query: string; selected: string }

const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]!);
const score = (w: Window) => w.correct.filter(Boolean).length;
const winner = (q: Question) => (score(q.bm25) > score(q.lc) ? "bm25" : score(q.lc) > score(q.bm25) ? "lc" : "tie");

export function mountExplorer(app: HTMLElement, data: StudyData): void {
  const byId = new Map(data.questions.map((q) => [q.id, q]));
  const prefs = readPrefs<Prefs>(PREFS_KEY, { dataset: "all", group: "all", query: "", selected: "banking77-66" });
  if (!DATASETS.some(([v]) => v === prefs.dataset)) prefs.dataset = "all";
  if (!GROUPS.some(([v]) => v === prefs.group)) prefs.group = "all";
  if (typeof prefs.query !== "string") prefs.query = "";
  if (!byId.has(prefs.selected)) prefs.selected = "banking77-66";

  app.innerHTML = `
  <div class="app__body">
    <div class="app__side">
      <div class="app__bar">
        <fieldset class="fieldset"><legend>Dataset</legend><div class="seg" id="f-dataset">${DATASETS.map(([v, t]) => `<button type="button" data-v="${v}">${t}</button>`).join("")}</div></fieldset>
        <fieldset class="fieldset"><legend>Which window holds the match</legend><div class="seg" id="f-group">${GROUPS.map(([v, t]) => `<button type="button" data-v="${v}">${t}</button>`).join("")}</div></fieldset>
        <div class="field"><label for="f-query">Find words in the question</label><input id="f-query" type="search" autocomplete="off" spellcheck="false"></div>
        <p class="app__count" id="f-count" aria-live="polite"></p>
      </div>
      <div class="qlist" role="region" aria-label="Questions">
        <p class="qlist__key">Each question shows how many of its 5 repeats each agent answered correctly.</p>
        <ol id="q-list"></ol>
        <div class="empty" id="q-empty" hidden><p class="empty__title">No question fits these filters</p><p class="small">Pick another dataset or group, or clear the search; all 180 questions stay in the list.</p>
        <button type="button" class="btn btn--secondary" id="q-reset">${ICON_RESET}Clear the filters</button></div>
        <div class="pager" id="q-pager">
          <button type="button" class="btn btn--secondary" id="q-prev">${ICON_PREV}<span>Previous questions</span></button>
          <button type="button" class="btn btn--secondary" id="q-next"><span>Next questions</span>${ICON_NEXT}</button>
          <p class="pager__state" id="q-page" aria-live="polite"></p>
        </div>
      </div>
    </div>
    <div class="detail" id="detail" aria-live="polite"></div>
  </div>`;

  const qList = app.querySelector<HTMLOListElement>("#q-list")!;
  const empty = app.querySelector<HTMLElement>("#q-empty")!;
  const count = app.querySelector<HTMLElement>("#f-count")!;
  const detail = app.querySelector<HTMLElement>("#detail")!;
  const query = app.querySelector<HTMLInputElement>("#f-query")!;
  query.value = prefs.query;
  let playback: Playback | undefined;

  const filtered = () => {
    const words = prefs.query.toLowerCase().trim();
    return data.questions.filter((q) => (prefs.dataset === "all" || q.dataset === prefs.dataset)
      && (prefs.group === "all" || q.group === prefs.group) && (!words || q.text.toLowerCase().includes(words)));
  };

  function syncSeg(id: string, value: string) {
    app.querySelectorAll<HTMLButtonElement>(`#${id} button`).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.v === value)));
  }

  let page = -1;
  const pagerEl = app.querySelector<HTMLElement>("#q-pager")!;
  const pageState = app.querySelector<HTMLElement>("#q-page")!;
  const prevBtn = app.querySelector<HTMLButtonElement>("#q-prev")!;
  const nextBtn = app.querySelector<HTMLButtonElement>("#q-next")!;

  function renderList() {
    syncSeg("f-dataset", prefs.dataset);
    syncSeg("f-group", prefs.group);
    const list = filtered();
    if (!list.some((q) => q.id === prefs.selected)) {
      prefs.selected = list[0]?.id ?? "";
      save();
    }
    count.textContent = `${list.length} of ${data.questions.length} questions`;
    empty.hidden = list.length > 0;
    const pages = Math.max(1, Math.ceil(list.length / PAGE));
    if (page < 0) { const at = list.findIndex((q) => q.id === prefs.selected); page = at >= 0 ? Math.floor(at / PAGE) : 0; }
    page = Math.min(Math.max(0, page), pages - 1);
    const shown = list.slice(page * PAGE, page * PAGE + PAGE);
    pagerEl.hidden = list.length <= PAGE;
    prevBtn.disabled = page === 0;
    nextBtn.disabled = page >= pages - 1;
    pageState.textContent = `Questions ${page * PAGE + 1} to ${page * PAGE + shown.length} of ${list.length}`;
    qList.innerHTML = shown.map((q) => `<li><button type="button" data-id="${q.id}" aria-current="${q.id === prefs.selected}">
      <span class="q-id">${NAMES[q.dataset]} question ${q.qi}</span><span class="q-text">${esc(q.text)}</span>
      <span class="q-score"><span class="key key--lc" aria-hidden="true"></span>long context ${score(q.lc)} <span class="key key--bm" aria-hidden="true"></span>BM25 ${score(q.bm25)}</span></button></li>`).join("");
  }

  function agentBlock(q: Question, arm: "lc" | "bm25", title: string): string {
    const w = q[arm];
    const goldList = w.gold_texts.map((g) => `<li>${esc(g.text)}</li>`).join("");
    return `<div class="agent" data-arm="${arm}">
      <p class="agent__name"><span class="key key--${arm === "lc" ? "lc" : "bm"}" aria-hidden="true"></span>${title}: correct in ${score(w)} of 5 repeats</p>
      <div class="strip" data-arm="${arm}" role="img" aria-label="${esc(title)}: ${w.n_examples} visible examples, ${w.gold_pos.length} with the gold label; the most similar example carries label ${w.nearest.label}${w.match ? ", the gold label" : ""}"></div>
      <ol class="reps" aria-label="Answers in the 5 repeats">${w.outputs.map((o, i) => `<li class="${w.correct[i] ? "is-ok" : ""}" data-rep="${i}">Repeat ${i + 1}: ${esc(o)}, ${w.correct[i] ? "correct" : "wrong"}<span class="sq" aria-hidden="true"></span></li>`).join("")}</ol>
      <dl class="evidence">
        <dt>Most similar visible example, position ${w.nearest.pos + 1} of ${w.n_examples}</dt>
        <dd>Label ${w.nearest.label}${w.match ? " (the gold label)" : ""}: ${esc(w.nearest.text)}</dd>
      </dl>
      ${goldList ? `<details class="gold"><summary>Examples with the gold label in this window: ${w.gold_pos.length}${ICON_CHEV}</summary><ul class="gold-list">${goldList}</ul></details>` : `<p class="gold-none">Examples with the gold label in this window: 0</p>`}
    </div>`;
  }

  function renderDetail() {
    playback?.dispose();
    playback = undefined;
    const q = byId.get(prefs.selected);
    if (!q) {
      detail.innerHTML = '<p class="detail__meta">No question selected. Clear the filters to compare the two agents.</p>';
      return;
    }
    const win = winner(q);
    detail.innerHTML = `
      <p class="detail__meta">${NAMES[q.dataset]} question ${q.qi}, gold label ${q.gold.join(" or ")}; ${GROUP_TEXT[q.group]}</p>
      <p class="detail__q">${esc(q.text)}</p>
      <p class="detail__meta">${win === "tie" ? "The two agents tie on this question." : `${win === "bm25" ? "BM25" : "Long context"} answers it correctly more often.`}</p>
      ${ARMS.map(([arm, title]) => agentBlock(q, arm, title)).join("")}
      <ul class="legend">${legendItems()}</ul>
      <div class="detail__actions">
        <button type="button" class="btn btn--secondary" id="replay">${ICON_PLAY}<span>Replay the 5 repeats</span></button>
        <button type="button" class="btn btn--primary" id="export">${ICON_DOWNLOAD}<span>Download this comparison</span></button>
        <p class="status-line" id="replay-state" aria-live="polite">All 5 repeats shown</p>
      </div>
      <p class="small" id="export-state" aria-live="polite"></p>`;
    detail.querySelectorAll<HTMLElement>(".agent").forEach((a) => strip(a.querySelector(".strip")!, q[a.dataset.arm as "lc" | "bm25"], a.dataset.arm as "lc" | "bm25"));
    wireReplay();
    detail.querySelector("#export")!.addEventListener("click", () => exportCase(q));
  }

  function wireReplay() {
    const btn = detail.querySelector<HTMLButtonElement>("#replay")!;
    const state = detail.querySelector<HTMLElement>("#replay-state")!;
    const reps = () => detail.querySelectorAll<HTMLElement>(".reps li");
    let status: "idle" | "playing" | "paused" | "done" = "idle";
    const setBtn = (playing: boolean, label: string) => { btn.innerHTML = `${playing ? ICON_PAUSE : ICON_PLAY}<span>${label}</span>`; };
    playback = new Playback(5, 900, (i) => {
      reps().forEach((li) => { const r = Number(li.dataset.rep); li.classList.toggle("is-dim", r > i); li.classList.toggle("is-now", r === i); });
      state.textContent = i === 4 ? "All 5 repeats shown" : `Repeat ${i + 1} of 5`;
    }, (s) => {
      status = s;
      if (s === "playing") setBtn(true, "Pause the replay");
      else if (s === "paused") { setBtn(false, "Resume the replay"); state.textContent = `Paused at ${state.textContent?.replace("Repeat ", "repeat ")}`; }
      else { setBtn(false, "Replay the 5 repeats"); reps().forEach((li) => li.classList.remove("is-now")); state.textContent = "All 5 repeats shown"; }
    });
    btn.addEventListener("click", () => {
      if (!playback) return;
      if (status === "playing") { playback.pause(); return; }
      if (reducedMotion.matches) { playback.jump(4); state.textContent = "All 5 repeats shown"; return; }
      if (status !== "paused") playback.jump(0);
      playback.play();
    });
  }

  function exportCase(q: Question) {
    const out = document.querySelector<HTMLElement>("#export-state")!;
    try {
      const agent = (w: Window) => ({ outputs: w.outputs, correct: w.correct, seeds: w.seeds, accuracy: score(w) / 5, match: w.match,
        nearest_label: w.nearest.label, n_examples: w.n_examples, gold_examples: w.gold_pos.length });
      downloadJson(`memoryagentbench-two-windows-${q.id}.json`, {
        kind: "question-comparison",
        question: { id: q.id, dataset: q.dataset, qi: q.qi, text: q.text, gold: q.gold, group: q.group },
        agents: { lc: agent(q.lc), bm25: agent(q.bm25) }, winner: winner(q),
      }, data, ["C5", "C6", "C13"]);
      out.textContent = `Downloaded memoryagentbench-two-windows-${q.id}.json; tools/check_export.py checks it against data.json.`;
    } catch {
      out.textContent = "The download could not start in this browser. The same fields are in data.json under questions.";
    }
  }

  function save() { writePrefs(PREFS_KEY, prefs); }

  app.querySelector("#f-dataset")!.addEventListener("click", (e) => {
    const b = (e.target as HTMLElement).closest<HTMLButtonElement>("button"); if (!b) return;
    prefs.dataset = b.dataset.v!; page = 0; save(); renderList(); renderDetail();
  });
  app.querySelector("#f-group")!.addEventListener("click", (e) => {
    const b = (e.target as HTMLElement).closest<HTMLButtonElement>("button"); if (!b) return;
    prefs.group = b.dataset.v!; page = 0; save(); renderList(); renderDetail();
  });
  query.addEventListener("input", () => { prefs.query = query.value; page = 0; save(); renderList(); renderDetail(); });
  prevBtn.addEventListener("click", () => { page -= 1; renderList(); });
  nextBtn.addEventListener("click", () => { page += 1; renderList(); });
  app.querySelector("#q-reset")!.addEventListener("click", () => {
    prefs.dataset = "all"; prefs.group = "all"; prefs.query = ""; query.value = ""; page = 0; save(); renderList(); renderDetail();
  });
  qList.addEventListener("click", (e) => {
    const b = (e.target as HTMLElement).closest<HTMLButtonElement>("button[data-id]"); if (!b) return;
    prefs.selected = b.dataset.id!; save(); renderList(); renderDetail();
    qList.querySelector<HTMLButtonElement>(`button[data-id="${prefs.selected}"]`)?.focus();
  });
  if (reducedMotion.matches) app.closest("section")?.setAttribute("data-motion-path", "static");

  let t = 0;
  new ResizeObserver(() => { clearTimeout(t); t = window.setTimeout(() => {
    const q = byId.get(prefs.selected);
    if (!q) return;
    detail.querySelectorAll<HTMLElement>(".agent").forEach((a) => strip(a.querySelector(".strip")!, q[a.dataset.arm as "lc" | "bm25"], a.dataset.arm as "lc" | "bm25"));
  }, 120); }).observe(detail);

  renderList();
  renderDetail();
}
