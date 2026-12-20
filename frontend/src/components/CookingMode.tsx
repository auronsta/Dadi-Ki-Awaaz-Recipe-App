"use client";

import { useEffect, useState } from "react";
import { ArrowLeft, ArrowRight, Pause, Play, RotateCcw, Timer, X } from "lucide-react";
import { HearDadiButton, type ClipController } from "./AudioClipPlayer";
import { CueChips } from "./CueChips";
import { formatDuration, type RecipeStep } from "@/lib/types";

export function CookingMode({
  title,
  steps,
  player,
  onClose,
}: {
  title: string;
  steps: RecipeStep[];
  player: ClipController;
  onClose: () => void;
}) {
  const [index, setIndex] = useState(0);
  const step = steps[index];

  const [secondsLeft, setSecondsLeft] = useState<number>(step.timer_seconds ?? 0);
  const [running, setRunning] = useState(false);

  useEffect(() => {
    setSecondsLeft(step.timer_seconds ?? 0);
    setRunning(false);
    player.stopClip();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [index, step.timer_seconds]);

  useEffect(() => {
    if (!running || secondsLeft <= 0) return;
    const timer = window.setInterval(() => {
      setSecondsLeft((prev) => {
        if (prev <= 1) {
          setRunning(false);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => window.clearInterval(timer);
  }, [running, secondsLeft]);

  const progress = Math.round(((index + 1) / steps.length) * 100);

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between gap-3">
        <div>
          <p className="text-xs font-bold uppercase tracking-wider text-[var(--saffron)]">
            Cooking Mode · Step {step.order} of {steps.length}
          </p>
          <h1 className="font-display text-2xl font-semibold text-[var(--ink)]">{title}</h1>
        </div>
        <button
          type="button"
          onClick={onClose}
          className="min-h-[44px] min-w-[44px] inline-flex items-center justify-center rounded-full border border-[var(--border-warm)] bg-[var(--cream-soft)] text-[var(--ink)] hover:bg-[#ffefd8] cursor-pointer"
          aria-label="Exit cooking mode"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <div className="h-2 w-full rounded-full bg-[#f1e1cc] overflow-hidden">
        <div
          className="h-full bg-[var(--saffron)] transition-all duration-300"
          style={{ width: `${progress}%` }}
        />
      </div>

      <article className="rounded-3xl border border-[var(--border-warm)] bg-[var(--cream-soft)] p-5 sm:p-7 shadow-sm space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <span className="inline-flex h-10 w-10 items-center justify-center rounded-full bg-[var(--saffron)] text-white font-display text-lg font-bold">
            {step.order}
          </span>
          <HearDadiButton
            clipId={`cook-step-${step.order}`}
            startMs={step.audio_start_ms}
            endMs={step.audio_end_ms}
            player={player}
          />
        </div>

        <p className="text-xl sm:text-2xl font-semibold leading-snug text-[var(--ink)]">
          {step.instruction_en}
        </p>

        <p className="text-base leading-relaxed text-[var(--ink-muted)] italic border-l-2 border-[#e9bc8a] pl-3.5">
          &ldquo;{step.instruction_hinglish}&rdquo;
        </p>

        <CueChips cues={step.cues} large />

        {step.timer_seconds !== null && (
          <div className="rounded-2xl border border-[#ebc28a] bg-[#fff4e2] p-4 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <Timer className="h-5 w-5 text-[var(--saffron)]" />
              <div>
                <div className="text-[11px] font-bold uppercase tracking-wider text-[var(--ink-muted)]">
                  Step timer
                </div>
                <div className="font-display text-3xl font-bold tabular-nums text-[var(--ink)]">
                  {secondsLeft === 0 ? "Done!" : formatDuration(secondsLeft)}
                </div>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => {
                  if (secondsLeft === 0) setSecondsLeft(step.timer_seconds ?? 0);
                  setRunning((r) => !r);
                }}
                className="min-h-[44px] inline-flex items-center gap-1.5 rounded-xl bg-[var(--saffron)] hover:bg-[var(--saffron-deep)] text-white font-semibold px-4 text-sm cursor-pointer"
              >
                {running ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
                {running ? "Pause" : secondsLeft === 0 ? "Restart" : "Start"}
              </button>
              <button
                type="button"
                onClick={() => {
                  setRunning(false);
                  setSecondsLeft(step.timer_seconds ?? 0);
                }}
                className="min-h-[44px] min-w-[44px] inline-flex items-center justify-center rounded-xl border border-[#dfb47f] bg-[var(--cream-soft)] text-[var(--saffron-deep)] hover:bg-[#ffefd8] cursor-pointer"
                aria-label="Reset timer"
              >
                <RotateCcw className="h-4 w-4" />
              </button>
            </div>
          </div>
        )}
      </article>

      <div className="grid grid-cols-2 gap-3">
        <button
          type="button"
          onClick={() => setIndex((i) => Math.max(0, i - 1))}
          disabled={index === 0}
          className="min-h-[52px] inline-flex items-center justify-center gap-2 rounded-2xl border border-[var(--border-warm)] bg-[var(--cream-soft)] font-semibold text-[var(--ink)] disabled:opacity-40 cursor-pointer disabled:cursor-not-allowed"
        >
          <ArrowLeft className="h-4 w-4" />
          Back
        </button>
        <button
          type="button"
          onClick={() => {
            if (index === steps.length - 1) onClose();
            else setIndex((i) => Math.min(steps.length - 1, i + 1));
          }}
          className="min-h-[52px] inline-flex items-center justify-center gap-2 rounded-2xl bg-[var(--saffron)] hover:bg-[var(--saffron-deep)] font-semibold text-white cursor-pointer"
        >
          {index === steps.length - 1 ? "Finish" : "Next step"}
          <ArrowRight className="h-4 w-4" />
        </button>
      </div>
    </div>
  );
}
