"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Pause, Volume2 } from "lucide-react";
import { formatMs } from "@/lib/types";

export interface ClipController {
  audioRef: React.RefObject<HTMLAudioElement | null>;
  activeClipId: string | null;
  playClip: (clipId: string, startMs: number, endMs: number) => void;
  stopClip: () => void;
  audioError: string | null;
}

export function useAudioClipPlayer(): ClipController {
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const stopAtMsRef = useRef<number | null>(null);
  const [activeClipId, setActiveClipId] = useState<string | null>(null);
  const [audioError, setAudioError] = useState<string | null>(null);

  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;

    const handleTimeUpdate = () => {
      if (stopAtMsRef.current !== null && audio.currentTime * 1000 >= stopAtMsRef.current) {
        audio.pause();
        stopAtMsRef.current = null;
        setActiveClipId(null);
      }
    };
    const handleEnded = () => {
      stopAtMsRef.current = null;
      setActiveClipId(null);
    };
    const handleError = () => {
      stopAtMsRef.current = null;
      setActiveClipId(null);
      setAudioError("Could not play this audio clip.");
    };

    audio.addEventListener("timeupdate", handleTimeUpdate);
    audio.addEventListener("ended", handleEnded);
    audio.addEventListener("error", handleError);
    return () => {
      audio.removeEventListener("timeupdate", handleTimeUpdate);
      audio.removeEventListener("ended", handleEnded);
      audio.removeEventListener("error", handleError);
    };
  });

  const stopClip = useCallback(() => {
    const audio = audioRef.current;
    if (audio) audio.pause();
    stopAtMsRef.current = null;
    setActiveClipId(null);
  }, []);

  const playClip = useCallback(
    (clipId: string, startMs: number, endMs: number) => {
      const audio = audioRef.current;
      if (!audio) return;
      setAudioError(null);

      if (activeClipId === clipId) {
        stopClip();
        return;
      }

      const safeStart = Math.max(0, startMs / 1000);
      stopAtMsRef.current = endMs > startMs ? endMs : null;
      setActiveClipId(clipId);

      const startPlayback = () => {
        audio.currentTime = safeStart;
        audio.play().catch(() => {
          stopAtMsRef.current = null;
          setActiveClipId(null);
          setAudioError("Tap again to allow audio playback.");
        });
      };

      if (audio.readyState >= 1) {
        startPlayback();
      } else {
        audio.addEventListener("loadedmetadata", startPlayback, { once: true });
        audio.load();
      }
    },
    [activeClipId, stopClip]
  );

  return { audioRef, activeClipId, playClip, stopClip, audioError };
}

export function HearDadiButton({
  clipId,
  startMs,
  endMs,
  player,
  compact = false,
}: {
  clipId: string;
  startMs: number;
  endMs: number;
  player: ClipController;
  compact?: boolean;
}) {
  const isPlaying = player.activeClipId === clipId;

  return (
    <button
      type="button"
      onClick={() => player.playClip(clipId, startMs, endMs)}
      aria-pressed={isPlaying}
      className={[
        "inline-flex items-center justify-center gap-1.5 rounded-full border font-semibold transition cursor-pointer",
        compact ? "min-h-[36px] px-3 py-1 text-xs" : "min-h-[42px] px-3.5 py-2 text-sm",
        isPlaying
          ? "bg-[var(--saffron)] border-[var(--saffron)] text-white shadow-sm"
          : "bg-[#fff1de] border-[#f0caa1] text-[var(--saffron-deep)] hover:bg-[#ffe4c2]",
      ].join(" ")}
    >
      {isPlaying ? <Pause className="h-3.5 w-3.5" /> : <Volume2 className="h-3.5 w-3.5" />}
      <span>{isPlaying ? "Playing..." : "Hear dadi"}</span>
      <span className={isPlaying ? "text-orange-100 tabular-nums" : "text-[#9a5c30] tabular-nums"}>
        {formatMs(startMs)}
      </span>
    </button>
  );
}
