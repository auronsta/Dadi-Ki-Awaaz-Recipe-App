"use client";

import { useState } from "react";
import { Check, Copy, MessageCircle, Share2 } from "lucide-react";

export function AskDadiCard({
  message,
  unconfirmedCount,
}: {
  message: string;
  unconfirmedCount: number;
}) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(message);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Fallback selection copy for older/restricted contexts.
      const ta = document.createElement("textarea");
      ta.value = message;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      document.body.removeChild(ta);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const handleShare = async () => {
    if (typeof navigator !== "undefined" && navigator.share) {
      try {
        await navigator.share({ title: "Confirm recipe with Dadi", text: message });
        return;
      } catch {
        // User cancelled or share unsupported; fall back to WhatsApp deep link.
      }
    }
    window.open(`https://wa.me/?text=${encodeURIComponent(message)}`, "_blank", "noopener,noreferrer");
  };

  return (
    <section className="rounded-2xl border border-[#ebc28a] bg-gradient-to-br from-[#fff5e4] to-[#fffaf2] p-4 sm:p-5 shadow-sm space-y-3">
      <div className="flex items-start justify-between gap-3">
        <div className="space-y-0.5">
          <h2 className="font-display text-xl font-semibold text-[var(--ink)] flex items-center gap-2">
            <MessageCircle className="h-5 w-5 text-[var(--saffron)]" />
            Ask dadi
          </h2>
          <p className="text-xs text-[var(--ink-muted)]">
            Ready-to-send WhatsApp message to double-check{" "}
            {unconfirmedCount > 0 ? `${unconfirmedCount} “andaaz se” item${unconfirmedCount === 1 ? "" : "s"}` : "details"}.
          </p>
        </div>
      </div>

      <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed text-[var(--ink)] bg-[var(--cream-soft)] border border-[var(--border-warm)] rounded-xl p-3.5">
        {message}
      </pre>

      <div className="flex flex-wrap gap-2.5">
        <button
          type="button"
          onClick={handleCopy}
          className="flex-1 min-w-[140px] min-h-[46px] inline-flex items-center justify-center gap-2 rounded-xl bg-[var(--saffron)] hover:bg-[var(--saffron-deep)] text-white font-semibold text-sm px-4 transition cursor-pointer"
        >
          {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
          {copied ? "Copied message!" : "Copy message"}
        </button>
        <button
          type="button"
          onClick={handleShare}
          className="flex-1 min-w-[140px] min-h-[46px] inline-flex items-center justify-center gap-2 rounded-xl border border-[#dfb47f] bg-[var(--cream-soft)] hover:bg-[#ffefd8] text-[var(--saffron-deep)] font-semibold text-sm px-4 transition cursor-pointer"
        >
          <Share2 className="h-4 w-4" />
          Share on WhatsApp
        </button>
      </div>
    </section>
  );
}
