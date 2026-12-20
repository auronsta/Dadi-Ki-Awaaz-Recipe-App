import { Ear, Eye, Hand, Wind } from "lucide-react";
import type { Cue, CueType } from "@/lib/types";

const CUE_META: Record<CueType, { label: string; style: string; Icon: typeof Eye }> = {
  look: {
    label: "Look",
    style: "bg-amber-50 border-amber-200 text-amber-900",
    Icon: Eye,
  },
  smell: {
    label: "Smell",
    style: "bg-orange-50 border-orange-200 text-orange-900",
    Icon: Wind,
  },
  sound: {
    label: "Sound",
    style: "bg-rose-50 border-rose-200 text-rose-900",
    Icon: Ear,
  },
  touch: {
    label: "Touch",
    style: "bg-emerald-50 border-emerald-200 text-emerald-900",
    Icon: Hand,
  },
};

export function CueChips({ cues, large = false }: { cues: Cue[]; large?: boolean }) {
  if (!cues.length) return null;

  return (
    <div className="space-y-1.5">
      <div className="text-[11px] font-bold uppercase tracking-wider text-[var(--ink-muted)]">
        Look for this
      </div>
      <div className="flex flex-wrap gap-2">
        {cues.map((cue, idx) => {
          const { label, style, Icon } = CUE_META[cue.type] ?? CUE_META.look;
          return (
            <div
              key={`${cue.type}-${idx}`}
              className={`inline-flex items-start gap-1.5 rounded-xl border px-3 py-1.5 ${style} ${
                large ? "text-sm leading-snug" : "text-xs leading-snug"
              }`}
            >
              <Icon className="h-3.5 w-3.5 mt-0.5 shrink-0" />
              <span>
                <strong className="font-semibold">{label}:</strong> {cue.text}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
