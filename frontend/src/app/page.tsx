"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import {
  AlertCircle,
  Loader2,
  Mic,
  Sparkles,
  Square,
  Upload,
  Volume2,
} from "lucide-react";
import { isLiveApiConfigured, uploadAndStartRecipe } from "@/lib/api";
import { formatDuration } from "@/lib/types";

export default function HomePage() {
  const router = useRouter();
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<Blob[]>([]);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [recording, setRecording] = useState(false);
  const [recordSeconds, setRecordSeconds] = useState(0);
  const [uploadStage, setUploadStage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const liveReady = isLiveApiConfigured();

  useEffect(() => {
    if (!recording) return;
    const id = window.setInterval(() => setRecordSeconds((s) => s + 1), 1000);
    return () => window.clearInterval(id);
  }, [recording]);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      streamRef.current?.getTracks().forEach((t) => t.stop());
    };
  }, [previewUrl]);

  const setFile = (file: File) => {
    setError(null);
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
  };

  const startRecording = async () => {
    setError(null);
    if (!navigator.mediaDevices?.getUserMedia) {
      setError("Audio recording is not supported in this browser. Please upload a clip instead.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      chunksRef.current = [];
      const recorder = new MediaRecorder(stream);
      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };
      recorder.onstop = () => {
        const mime = recorder.mimeType || "audio/webm";
        const ext = mime.includes("mp4") ? "m4a" : mime.includes("ogg") ? "ogg" : "webm";
        const blob = new Blob(chunksRef.current, { type: mime });
        setFile(new File([blob], `dadi-recording.${ext}`, { type: mime }));
        stream.getTracks().forEach((t) => t.stop());
      };
      recorderRef.current = recorder;
      setRecordSeconds(0);
      recorder.start();
      setRecording(true);
    } catch {
      setError("Microphone access was denied. Please allow mic access or upload an audio/video file.");
    }
  };

  const stopRecording = () => {
    recorderRef.current?.stop();
    setRecording(false);
  };

  const handleSubmit = async () => {
    if (!selectedFile) return;
    setError(null);
    try {
      const recipeId = await uploadAndStartRecipe(selectedFile, (stage) => setUploadStage(stage));
      router.push(`/recipes/${encodeURIComponent(recipeId)}`);
    } catch (err) {
      setUploadStage(null);
      setError(err instanceof Error ? err.message : "Upload failed. Please try again.");
    }
  };

  return (
    <div className="space-y-7 pt-2 sm:pt-6">
      <header className="text-center space-y-3">
        <div className="inline-flex items-center gap-2 rounded-full border border-[#ebc28a] bg-[#fff2dc] px-3.5 py-1 text-xs font-semibold text-[var(--saffron-deep)]">
          <Volume2 className="h-3.5 w-3.5" />
          Preserve every family recipe in their real voice
        </div>
        <h1 className="font-display text-4xl sm:text-5xl font-bold tracking-tight text-[var(--ink)]">
          Dadi ki Awaaz
        </h1>
        <p className="max-w-lg mx-auto text-sm sm:text-base leading-relaxed text-[var(--ink-muted)]">
          Record or upload a Hinglish clip of an elder cooking a winter favourite. Get a
          step-by-step recipe with “thoda sa” estimates, sensory cues, timers, and Dadi&apos;s
          original voice clipped to every step.
        </p>
      </header>

      {/* Primary offline demo CTA */}
      <button
        type="button"
        onClick={() => router.push("/recipes/demo")}
        className="w-full min-h-[58px] rounded-2xl bg-[var(--saffron)] hover:bg-[var(--saffron-deep)] text-white font-semibold text-base px-5 py-3.5 shadow-md shadow-orange-900/15 flex items-center justify-center gap-2.5 transition cursor-pointer"
      >
        <Sparkles className="h-5 w-5" />
        Try sample recipe — Gajar ka Halwa (Offline)
      </button>

      {/* Record / upload card */}
      <section className="rounded-3xl border border-[var(--border-warm)] bg-[var(--cream-soft)] p-5 sm:p-6 shadow-sm space-y-5">
        <div className="flex items-center justify-between gap-2">
          <h2 className="font-display text-xl font-semibold text-[var(--ink)]">
            Add your own recording
          </h2>
          <span
            className={`rounded-full px-2.5 py-1 text-[11px] font-semibold ${
              liveReady
                ? "bg-emerald-50 text-emerald-800 border border-emerald-200"
                : "bg-amber-50 text-amber-800 border border-amber-200"
            }`}
          >
            {liveReady ? "AWS Connected" : "Demo Mode Only"}
          </span>
        </div>

        <div className="grid sm:grid-cols-2 gap-3">
          <button
            type="button"
            onClick={recording ? stopRecording : startRecording}
            disabled={uploadStage !== null}
            className={[
              "min-h-[84px] rounded-2xl border-2 px-4 py-4 flex flex-col items-center justify-center gap-1.5 font-semibold text-sm transition cursor-pointer disabled:opacity-50",
              recording
                ? "border-red-500 bg-red-50 text-red-800 animate-pulse"
                : "border-[var(--border-warm)] bg-[#fff7eb] hover:border-[#dfb47f] text-[var(--ink)]",
            ].join(" ")}
          >
            {recording ? (
              <>
                <Square className="h-5 w-5 fill-red-600 text-red-600" />
                <span>Stop recording ({formatDuration(recordSeconds)})</span>
              </>
            ) : (
              <>
                <Mic className="h-5 w-5 text-[var(--saffron)]" />
                <span>Record voice clip</span>
              </>
            )}
          </button>

          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={uploadStage !== null || recording}
            className="min-h-[84px] rounded-2xl border-2 border-dashed border-[#dfc4a4] bg-[#fffaf2] hover:border-[var(--saffron)] px-4 py-4 flex flex-col items-center justify-center gap-1.5 font-semibold text-sm text-[var(--ink)] transition cursor-pointer disabled:opacity-50"
          >
            <Upload className="h-5 w-5 text-[var(--saffron)]" />
            <span>Upload audio / video</span>
            <span className="text-[11px] font-normal text-[var(--ink-muted)]">
              mp3, m4a, wav, mp4, webm
            </span>
          </button>
          <input
            ref={fileInputRef}
            type="file"
            accept="audio/*,video/*"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) setFile(f);
            }}
          />
        </div>

        {selectedFile && previewUrl && (
          <div className="rounded-2xl border border-[var(--border-warm)] bg-[#fff8ef] p-4 space-y-3">
            <div className="flex items-center justify-between gap-2 text-sm">
              <span className="font-semibold truncate">{selectedFile.name}</span>
              <span className="text-xs text-[var(--ink-muted)] shrink-0">
                {(selectedFile.size / (1024 * 1024)).toFixed(2)} MB
              </span>
            </div>
            <audio controls src={previewUrl} className="w-full h-10" />
            <button
              type="button"
              onClick={handleSubmit}
              disabled={uploadStage !== null}
              className="w-full min-h-[48px] rounded-xl bg-[#2b1810] hover:bg-[#42261a] text-white font-semibold text-sm px-4 flex items-center justify-center gap-2 transition cursor-pointer disabled:opacity-60"
            >
              {uploadStage ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  {uploadStage}
                </>
              ) : (
                "Turn into structured recipe"
              )}
            </button>
          </div>
        )}

        {error && (
          <div
            role="alert"
            className="rounded-xl border border-red-200 bg-red-50 px-3.5 py-3 text-sm text-red-900 flex items-start gap-2.5"
          >
            <AlertCircle className="h-4 w-4 mt-0.5 shrink-0 text-red-600" />
            <span>{error}</span>
          </div>
        )}
      </section>

      <section className="grid grid-cols-3 gap-2.5 text-center">
        {[
          ["Voice-anchored", "“Hear dadi” plays the exact moment"],
          ["“Thoda sa” AI", "Ranges + confidence badges"],
          ["Ask dadi", "1-tap WhatsApp follow-up"],
        ].map(([heading, desc]) => (
          <div
            key={heading}
            className="rounded-2xl border border-[var(--border-warm)] bg-[var(--cream-soft)]/90 px-2.5 py-3.5 space-y-1"
          >
            <div className="font-display text-sm font-semibold text-[var(--saffron-deep)]">
              {heading}
            </div>
            <p className="text-[11px] leading-snug text-[var(--ink-muted)]">{desc}</p>
          </div>
        ))}
      </section>
    </div>
  );
}
