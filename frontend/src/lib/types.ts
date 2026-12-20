export interface EstimatedAmount {
  low: number;
  high: number;
  unit: string;
}

export interface Ingredient {
  name: string;
  spoken_phrase: string;
  estimated_amount: EstimatedAmount;
  confidence: number;
  needs_confirmation: boolean;
  audio_start_ms: number;
  audio_end_ms: number;
}

export type CueType = "look" | "smell" | "sound" | "touch";

export interface Cue {
  type: CueType;
  text: string;
}

export interface RecipeStep {
  order: number;
  instruction_en: string;
  instruction_hinglish: string;
  cues: Cue[];
  timer_seconds: number | null;
  audio_start_ms: number;
  audio_end_ms: number;
}

export interface Recipe {
  title: string;
  servings_guess: string;
  ingredients: Ingredient[];
  steps: RecipeStep[];
  ask_dadi_message: string;
}

export type RecipeStatus = "transcribing" | "structuring" | "ready" | "failed";

export interface RecipeStatusResponse {
  id: string;
  status: RecipeStatus;
  audio_url?: string | null;
  recipe?: Recipe;
  error?: string;
  updated_at?: string;
}

export function formatRange(amount: EstimatedAmount): string {
  const fmt = (n: number) => (Number.isInteger(n) ? String(n) : n.toFixed(2).replace(/\.?0+$/, ""));
  return amount.low === amount.high
    ? `${fmt(amount.low)} ${amount.unit}`
    : `${fmt(amount.low)}–${fmt(amount.high)} ${amount.unit}`;
}

export function formatDuration(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return m > 0 ? `${m}:${String(s).padStart(2, "0")}` : `0:${String(s).padStart(2, "0")}`;
}

export function formatMs(ms: number): string {
  return formatDuration(Math.max(0, Math.floor(ms / 1000)));
}
