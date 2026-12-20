"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  ChefHat,
  Loader2,
  Timer,
  Users,
  Volume2,
} from "lucide-react";
import { HearDadiButton, useAudioClipPlayer } from "@/components/AudioClipPlayer";
import { AskDadiCard } from "@/components/AskDadiCard";
import { CookingMode } from "@/components/CookingMode";
import { CueChips } from "@/components/CueChips";
import { getRecipeStatus, loadDemoRecipe } from "@/lib/api";
import { formatDuration, formatRange, type Recipe, type RecipeStatus } from "@/lib/types";

const STATUS_COPY: Record<Exclude<RecipeStatus, "ready" | "failed">, { title: string; subtitle: string }> = {
  transcribing: {
    title: "Listening to Dadi’s voice...",
    subtitle: "Amazon Transcribe (hi-IN) is extracting word-level timestamps from your clip.",
  },
  structuring: {
    title: "Structuring the recipe...",
    subtitle: "Strands Agents on Amazon Bedrock is resolving “thoda sa” quantities, cues, and timers.",
  },
};

export default function RecipePage() {
  const params = useParams<{ id: string }>();
  const recipeId = params?.id ?? "demo";
  const isDemo = recipeId === "demo";

  const [status, setStatus] = useState<RecipeStatus>("transcribing");
  const [recipe, setRecipe] = useState<Recipe | null>(null);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [cookingMode, setCookingMode] = useState(false);

  const player = useAudioClipPlayer();

  useEffect(() => {
    let cancelled = false;
    let timerId: number | undefined;

    if (isDemo) {
      loadDemoRecipe()
        .then(({ recipe: demoRecipe, audioUrl: demoAudio }) => {
          if (cancelled) return;
          setRecipe(demoRecipe);
          setAudioUrl(demoAudio);
          setStatus("ready");
        })
        .catch((err) => {
          if (cancelled) return;
          setError(err instanceof Error ? err.message : "Could not load demo recipe.");
          setStatus("failed");
        });
      return () => {
        cancelled = true;
      };
    }

    const poll = async () => {
      try {
        const res = await getRecipeStatus(recipeId);
        if (cancelled) return;
        setStatus(res.status);
        if (res.audio_url) setAudioUrl(res.audio_url);
        if (res.status === "ready" && res.recipe) {
          setRecipe(res.recipe);
          return;
        }
        if (res.status === "failed") {
          setError(res.error || "Recipe extraction failed.");
          return;
        }
        timerId = window.setTimeout(poll, 2500);
      } catch (err) {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : "Could not reach the backend API.");
        setStatus("failed");
      }
    };

    poll();
    return () => {
      cancelled = true;
      if (timerId !== undefined) window.clearTimeout(timerId);
    };
  }, [recipeId, isDemo]);

  const unconfirmedCount = useMemo(
    () => recipe?.ingredients.filter((i) => i.needs_confirmation || i.confidence < 0.6).length ?? 0,
    [recipe]
  );

  if (status === "failed") {
    return (
      <div className="space-y-5 pt-4">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 text-sm font-semibold text-[var(--saffron-deep)] hover:underline"
        >
          <ArrowLeft className="h-4 w-4" />
          Back home
        </Link>
        <div className="rounded-3xl border border-red-200 bg-red-50 p-6 space-y-3 text-red-950">
          <div className="flex items-center gap-2 font-display text-2xl font-semibold">
            <AlertTriangle className="h-6 w-6 text-red-600" />
            Couldn&apos;t process this recipe
          </div>
          <p className="text-sm leading-relaxed">{error}</p>
          <div className="flex flex-wrap gap-2.5 pt-2">
            <Link
              href="/"
              className="min-h-[44px] inline-flex items-center justify-center rounded-xl bg-[var(--saffron)] text-white font-semibold text-sm px-4"
            >
              Try another recording
            </Link>
            <Link
              href="/recipes/demo"
              className="min-h-[44px] inline-flex items-center justify-center rounded-xl border border-red-200 bg-white text-red-900 font-semibold text-sm px-4"
            >
              Open sample recipe
            </Link>
          </div>
        </div>
      </div>
    );
  }

  if (status !== "ready" || !recipe) {
    const copy = status === "structuring" ? STATUS_COPY.structuring : STATUS_COPY.transcribing;
    return (
      <div className="pt-8 space-y-6">
        <div className="rounded-3xl border border-[var(--border-warm)] bg-[var(--cream-soft)] p-7 sm:p-9 text-center space-y-5 shadow-sm">
          <div className="mx-auto h-14 w-14 rounded-full bg-[#fff1de] flex items-center justify-center">
            <Loader2 className="h-7 w-7 text-[var(--saffron)] animate-spin" />
          </div>
          <div className="space-y-1.5">
            <h1 className="font-display text-2xl sm:text-3xl font-semibold text-[var(--ink)]">
              {copy.title}
            </h1>
            <p className="text-sm text-[var(--ink-muted)] max-w-md mx-auto">{copy.subtitle}</p>
          </div>
          <div className="flex items-center justify-center gap-2 pt-2 text-xs font-semibold">
            {(["transcribing", "structuring", "ready"] as const).map((stepKey, idx) => {
              const active = status === stepKey;
              const done = stepKey === "transcribing" && status === "structuring";
              return (
                <div key={stepKey} className="flex items-center gap-2">
                  <span
                    className={`rounded-full px-3 py-1 border ${
                      done
                        ? "bg-emerald-50 border-emerald-200 text-emerald-800"
                        : active
                          ? "bg-[var(--saffron)] border-[var(--saffron)] text-white"
                          : "bg-[#faf3e9] border-[var(--border-warm)] text-[var(--ink-muted)]"
                    }`}
                  >
                    {idx + 1}. {stepKey}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-4">
      {/* Shared single HTML5 audio player for every "Hear dadi" clip */}
      {audioUrl && <audio ref={player.audioRef} src={audioUrl} preload="metadata" className="hidden" />}

      {cookingMode ? (
        <CookingMode
          title={recipe.title}
          steps={recipe.steps}
          player={player}
          onClose={() => {
            player.stopClip();
            setCookingMode(false);
          }}
        />
      ) : (
        <>
          <div className="flex items-center justify-between gap-3">
            <Link
              href="/"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-[var(--saffron-deep)] hover:underline"
            >
              <ArrowLeft className="h-4 w-4" />
              Back home
            </Link>
            {isDemo && (
              <span className="rounded-full border border-[#ebc28a] bg-[#fff2dc] px-3 py-1 text-[11px] font-semibold text-[var(--saffron-deep)]">
                Offline sample · No AWS calls
              </span>
            )}
          </div>

          <header className="rounded-3xl border border-[var(--border-warm)] bg-[var(--cream-soft)] p-5 sm:p-6 shadow-sm space-y-4">
            <div className="space-y-1.5">
              <h1 className="font-display text-3xl sm:text-4xl font-bold leading-tight text-[var(--ink)]">
                {recipe.title}
              </h1>
              <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-[var(--ink-muted)]">
                <span className="inline-flex items-center gap-1.5">
                  <Users className="h-4 w-4 text-[var(--saffron)]" />
                  {recipe.servings_guess}
                </span>
                <span>{recipe.ingredients.length} ingredients</span>
                <span>{recipe.steps.length} steps</span>
              </div>
            </div>

            {audioUrl && (
              <div className="rounded-2xl border border-[var(--border-warm)] bg-[#fff7ec] p-3 space-y-1.5">
                <div className="flex items-center gap-1.5 text-xs font-semibold text-[var(--saffron-deep)]">
                  <Volume2 className="h-3.5 w-3.5" />
                  Full narration (or tap “Hear dadi” on any item below)
                </div>
                <audio controls src={audioUrl} className="w-full h-9" />
              </div>
            )}

            {player.audioError && (
              <p className="text-xs font-medium text-red-700">{player.audioError}</p>
            )}

            <button
              type="button"
              onClick={() => setCookingMode(true)}
              className="w-full min-h-[52px] rounded-2xl bg-[var(--saffron)] hover:bg-[var(--saffron-deep)] text-white font-semibold text-base px-4 flex items-center justify-center gap-2 shadow-sm transition cursor-pointer"
            >
              <ChefHat className="h-5 w-5" />
              Start Cooking Mode
            </button>
          </header>

          {/* Ingredients with green/amber confidence badges */}
          <section className="space-y-3">
            <div className="flex items-baseline justify-between gap-2">
              <h2 className="font-display text-2xl font-semibold text-[var(--ink)]">Ingredients</h2>
              {unconfirmedCount > 0 && (
                <span className="text-xs font-semibold text-amber-800">
                  {unconfirmedCount} need confirmation
                </span>
              )}
            </div>

            <div className="space-y-2.5">
              {recipe.ingredients.map((ing, idx) => {
                const needsConfirm = ing.needs_confirmation || ing.confidence < 0.6;
                return (
                  <div
                    key={`${ing.name}-${idx}`}
                    className={`rounded-2xl border p-4 bg-[var(--cream-soft)] space-y-2.5 ${
                      needsConfirm ? "border-amber-300 bg-[#fffaf1]" : "border-[var(--border-warm)]"
                    }`}
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div className="space-y-0.5">
                        <h3 className="font-semibold text-[var(--ink)]">{ing.name}</h3>
                        <p className="text-xs text-[var(--ink-muted)] italic">
                          Dadi said: “{ing.spoken_phrase}”
                        </p>
                      </div>
                      <span
                        className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-1 text-xs font-semibold ${
                          needsConfirm
                            ? "bg-amber-100 border-amber-300 text-amber-900"
                            : "bg-emerald-50 border-emerald-200 text-emerald-800"
                        }`}
                      >
                        {needsConfirm ? (
                          <>
                            <AlertTriangle className="h-3 w-3" />
                            Confirm with dadi
                          </>
                        ) : (
                          <>
                            <CheckCircle2 className="h-3 w-3" />
                            {Math.round(ing.confidence * 100)}% sure
                          </>
                        )}
                      </span>
                    </div>

                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="text-sm">
                        <span className="font-bold text-[var(--saffron-deep)]">
                          {formatRange(ing.estimated_amount)}
                        </span>
                        <span className="text-xs text-[var(--ink-muted)] ml-2">
                          ({Math.round(ing.confidence * 100)}% confidence)
                        </span>
                      </div>
                      <HearDadiButton
                        clipId={`ing-${idx}`}
                        startMs={ing.audio_start_ms}
                        endMs={ing.audio_end_ms}
                        player={player}
                        compact
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </section>

          {/* Ask dadi WhatsApp generator */}
          <AskDadiCard message={recipe.ask_dadi_message} unconfirmedCount={unconfirmedCount} />

          {/* Steps with sensory cues & Hear dadi */}
          <section className="space-y-3">
            <h2 className="font-display text-2xl font-semibold text-[var(--ink)]">Steps</h2>
            <div className="space-y-3.5">
              {recipe.steps.map((step) => (
                <article
                  key={step.order}
                  className="rounded-2xl border border-[var(--border-warm)] bg-[var(--cream-soft)] p-4 sm:p-5 space-y-3.5 shadow-sm"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2.5">
                      <span className="inline-flex h-8 w-8 items-center justify-center rounded-full bg-[var(--saffron)] text-white font-display text-sm font-bold">
                        {step.order}
                      </span>
                      {step.timer_seconds !== null && (
                        <span className="inline-flex items-center gap-1 rounded-full border border-[#ebc28a] bg-[#fff4e2] px-2.5 py-1 text-xs font-semibold text-[var(--saffron-deep)]">
                          <Timer className="h-3.5 w-3.5" />
                          {formatDuration(step.timer_seconds)} timer
                        </span>
                      )}
                    </div>
                    <HearDadiButton
                      clipId={`step-${step.order}`}
                      startMs={step.audio_start_ms}
                      endMs={step.audio_end_ms}
                      player={player}
                      compact
                    />
                  </div>

                  <p className="text-base font-semibold leading-snug text-[var(--ink)]">
                    {step.instruction_en}
                  </p>
                  <p className="text-sm leading-relaxed text-[var(--ink-muted)] italic border-l-2 border-[#e9bc8a] pl-3">
                    “{step.instruction_hinglish}”
                  </p>

                  <CueChips cues={step.cues} />
                </article>
              ))}
            </div>
          </section>
        </>
      )}
    </div>
  );
}
