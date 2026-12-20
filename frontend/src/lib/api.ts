import type { Recipe, RecipeStatusResponse } from "./types";

const API_BASE = (process.env.NEXT_PUBLIC_API_URL ?? "").replace(/\/+$/, "");

export const isLiveApiConfigured = (): boolean => API_BASE.length > 0;

async function readErrorMessage(res: Response, fallback: string): Promise<string> {
  try {
    const data = await res.json();
    if (typeof data?.error === "string" && data.error.trim()) return data.error;
  } catch {
    // Ignore non-JSON error bodies.
  }
  return fallback;
}

export async function loadDemoRecipe(): Promise<{ recipe: Recipe; audioUrl: string }> {
  const res = await fetch("/samples/gajar-ka-halwa-recipe.json", { cache: "force-cache" });
  if (!res.ok) {
    throw new Error("Could not load bundled sample recipe.");
  }
  const recipe = (await res.json()) as Recipe;
  return { recipe, audioUrl: "/samples/gajar-ka-halwa.m4a" };
}

export async function uploadAndStartRecipe(
  file: File,
  onStage?: (stage: string) => void
): Promise<string> {
  if (!API_BASE) {
    throw new Error(
      "Live AWS backend is not connected yet. Set NEXT_PUBLIC_API_URL in frontend/.env.local after running sam deploy, or tap 'Try sample recipe' to explore offline."
    );
  }

  onStage?.("Preparing secure upload...");
  const contentType = file.type || "audio/webm";
  const urlRes = await fetch(`${API_BASE}/upload-url`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      filename: file.name || "recording.webm",
      content_type: contentType,
      size_bytes: file.size,
    }),
  });
  if (!urlRes.ok) {
    throw new Error(await readErrorMessage(urlRes, "Failed to get upload URL."));
  }
  const { recipe_id, s3_key, upload_url } = (await urlRes.json()) as {
    recipe_id: string;
    s3_key: string;
    upload_url: string;
  };

  onStage?.("Uploading audio to Amazon S3...");
  const putRes = await fetch(upload_url, {
    method: "PUT",
    headers: { "Content-Type": contentType },
    body: file,
  });
  if (!putRes.ok) {
    throw new Error("Audio upload to storage failed. Please check your connection and retry.");
  }

  onStage?.("Starting Hindi transcription...");
  const startRes = await fetch(`${API_BASE}/recipes`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ recipe_id, s3_key }),
  });
  if (!startRes.ok) {
    throw new Error(await readErrorMessage(startRes, "Failed to start recipe processing."));
  }

  return recipe_id;
}

export async function getRecipeStatus(recipeId: string): Promise<RecipeStatusResponse> {
  if (!API_BASE) {
    throw new Error(
      "Live AWS backend is not configured (NEXT_PUBLIC_API_URL is empty). Open the offline demo recipe instead."
    );
  }
  const res = await fetch(`${API_BASE}/recipes/${encodeURIComponent(recipeId)}`, {
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(await readErrorMessage(res, "Could not fetch recipe status."));
  }
  return (await res.json()) as RecipeStatusResponse;
}
