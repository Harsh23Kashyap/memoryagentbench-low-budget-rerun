// Loads public/data.json, which build/project_data.py writes from validated results only.
export interface Gap { point: number; ci95: [number, number]; n: number }
export interface Window {
  n_examples: number;
  gold_pos: number[];
  gold_texts: { pos: number; text: string; label: string }[];
  nearest: { pos: number; text: string; label: string; jaccard: number };
  match: boolean;
  outputs: string[];
  correct: boolean[];
  seeds: number[];
  chunk?: number;
}
export interface Question {
  id: string;
  dataset: "banking77" | "clinc150";
  qi: number;
  text: string;
  gold: string[];
  group: "both" | "only_bm25" | "only_lc" | "neither";
  lc: Window;
  bm25: Window;
}
export interface StudyData {
  schema: number;
  package_version: string;
  data_sha256: string;
  claims: { id: string; text: string; display_values: string[] }[];
  study: {
    primary: Gap & { verdict: string; paper_table18_gap: number };
    datasets: Record<string, { n: number; acc_lc: number; acc_bm25: number; gap: number; ci95: [number, number]; discordant: Gap; concordant: Gap }>;
    mechanism: { nn_concordant_gap: Gap; nn_discordant_aligned_gap: Gap };
    margin: number;
    amendment_1: {
      sealed_at: string;
      primary: Gap & { verdict: string };
      new: Gap & { verdict: string };
      datasets: Record<string, { n: number; acc_lc: number; acc_bm25: number; gap: number; ci95: [number, number] }>;
      mechanism_pooled: { nn_concordant_gap: Gap; nn_discordant_aligned_gap: Gap };
      mechanism_new: { nn_concordant_gap: Gap; nn_discordant_aligned_gap: Gap };
      rerun_matched: boolean;
    };
    reanalysis: {
      heldout_only_bm25: { n: number; acc_lc: number; acc_bm25: number; gap: Gap };
      heldout_only_lc: { n: number; acc_lc: number; acc_bm25: number; gap: Gap };
      heldout_aligned_contexts: { point: number; ci95: [number, number]; contexts: number };
      new_300_contexts: { point: number; ci95: [number, number]; contexts: number };
    };
    amendment_2: {
      verdict: string;
      calls: number;
      call_errors: number;
      levels: Record<string, number>;
      removal: Gap;
      removal_contexts: Gap & { contexts: number };
      insertion: Gap;
      insertion_contexts: Gap & { contexts: number };
      removal_total: Gap;
      far_remove_vs_original: Gap;
      rerun_matched: boolean;
    };
  };
  questions: Question[];
  redaction: { fields_checked: number; replaced: number; marker: string };
}

export async function loadData(): Promise<StudyData> {
  const res = await fetch(new URL("data.json", document.baseURI), { cache: "no-store" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const data = (await res.json()) as StudyData;
  if (data.schema !== 1 || !Array.isArray(data.claims) || !Array.isArray(data.questions) || !data.study?.primary) throw new Error("unexpected data shape");
  return data;
}
