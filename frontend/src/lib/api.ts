export interface WordCandidate {
  word: string;
  probability: number;
}

export interface HeadReport {
  head: number;
  name: string;
  sleeping: boolean;
  top_word: string;
  probability: number;
  looked_at_word: string;
  looked_at_index: number;
  attention_strength: number;
  vote_weight?: number;
  token_attentions: number[];
  top_candidates: WordCandidate[];
}

export interface LayerReport {
  layer: number;
  top_word: string;
  probability: number;
  top_candidates: WordCandidate[];
}

export interface StepResponse {
  mode: "transformer" | "ngram";
  selection_mode: "most_likely" | "sample";
  prompt: string;
  chosen_word: string;
  chosen_id: number;
  updated_story: string;
  context_tokens: string[];
  unknown_words?: string[];
  active_head_count: number;
  all_heads_sleeping: boolean;
  fallback_used?: boolean;
  heads: HeadReport[];
  overall_top: WordCandidate[];
  layers: LayerReport[];
}

export interface HealthResponse {
  status: string;
  device: string;
  vocab_size: number;
  transformer_ready: boolean;
  transformer_params: number;
  ngram_ready: boolean;
  bootstrapped_sample: boolean;
}

export interface FriendPoint {
  word: string;
  similarity: number;
  x?: number;
  y?: number;
}

export interface NeighborsResponse {
  word: string;
  source: string;
  friends: FriendPoint[];
}

export interface OddOneOutResponse {
  anchor: string;
  words: string[];
  outlier: string;
  cluster: string[];
  source: string;
}

export interface CustomNgramRow {
  word: string;
  total_seen: number;
  followers: { word: string; count: number }[];
}

export interface CustomNgramResponse {
  vocab_size: number;
  sentence_count: number;
  tally_rows: CustomNgramRow[];
  prompt: string;
  generated_story: string;
}

export function getApiBase(): string {
  if (process.env.NEXT_PUBLIC_API_URL) {
    return process.env.NEXT_PUBLIC_API_URL.replace(/\/+$/, "");
  }
  if (typeof window !== "undefined" && window.location.protocol !== "file:") {
    // During `npm run dev` on port 3000, talk to the local FastAPI backend on port 8000.
    if (window.location.port === "3000") {
      return "http://127.0.0.1:8000";
    }
    // Otherwise (served by FastAPI locally, in Docker, or on HF Spaces), use same-origin.
    return "";
  }
  return "http://127.0.0.1:8000";
}

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await fetch(`${getApiBase()}/health`);
  if (!res.ok) throw new Error(`Health check failed (${res.status})`);
  return res.json();
}

export async function fetchStep(params: {
  prompt: string;
  temperature: number;
  repetition_penalty: number;
  mode: "transformer" | "ngram";
  muted_heads: number[];
  top_k?: number;
  /** Sampling is opt-in; normal story generation always commits the top choice. */
  selection_mode?: "most_likely" | "sample";
}): Promise<StepResponse> {
  const res = await fetch(`${getApiBase()}/step`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ top_k: 40, selection_mode: "most_likely", ...params }),
  });
  if (!res.ok) throw new Error(`Step failed (${res.status})`);
  return res.json();
}

export async function fetchNeighbors(word: string, topK = 7): Promise<NeighborsResponse> {
  const res = await fetch(
    `${getApiBase()}/neighbors?word=${encodeURIComponent(word)}&top_k=${topK}`
  );
  if (!res.ok) throw new Error(`Neighbors failed (${res.status})`);
  return res.json();
}

export async function fetchOddOneOut(seedWord?: string): Promise<OddOneOutResponse> {
  const qs = seedWord ? `?seed_word=${encodeURIComponent(seedWord)}` : "";
  const res = await fetch(`${getApiBase()}/odd-one-out${qs}`);
  if (!res.ok) throw new Error(`Odd-one-out failed (${res.status})`);
  return res.json();
}

export async function trainCustomNgram(params: {
  corpus_text: string;
  prompt?: string;
  temperature?: number;
  repetition_penalty?: number;
  steps?: number;
}): Promise<CustomNgramResponse> {
  const res = await fetch(`${getApiBase()}/custom-ngram`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  if (!res.ok) throw new Error(`Custom N-gram failed (${res.status})`);
  return res.json();
}

export function formatTokenLabel(tok: string): string {
  if (tok === ".") return "Period .";
  if (tok === ",") return "Comma ,";
  if (tok === "!") return "Wow !";
  if (tok === "?") return "Ask ?";
  if (tok === "<eos>") return "The End";
  return tok;
}
