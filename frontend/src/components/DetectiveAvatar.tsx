"use client";

import React from "react";
import { Moon, Sun, Eye, Sparkles } from "lucide-react";
import { HeadReport, formatTokenLabel } from "@/lib/api";

export const HEAD_THEMES = [
  {
    name: "Scout",
    badge: "Head 1",
    bg: "#DBEAFE",
    body: "#3B82F6",
    border: "border-blue-300",
    glow: "shadow-blue-200/70",
    bar: "bg-blue-500",
    pill: "bg-blue-100 text-blue-800",
  },
  {
    name: "Sprout",
    badge: "Head 2",
    bg: "#D1FAE5",
    body: "#10B981",
    border: "border-emerald-300",
    glow: "shadow-emerald-200/70",
    bar: "bg-emerald-500",
    pill: "bg-emerald-100 text-emerald-800",
  },
  {
    name: "Sunny",
    badge: "Head 3",
    bg: "#FEF3C7",
    body: "#F59E0B",
    border: "border-amber-300",
    glow: "shadow-amber-200/70",
    bar: "bg-amber-500",
    pill: "bg-amber-100 text-amber-800",
  },
  {
    name: "Pip",
    badge: "Head 4",
    bg: "#FCE7F3",
    body: "#EC4899",
    border: "border-pink-300",
    glow: "shadow-pink-200/70",
    bar: "bg-pink-500",
    pill: "bg-pink-100 text-pink-800",
  },
  {
    name: "Nova",
    badge: "Head 5",
    bg: "#EDE9FE",
    body: "#8B5CF6",
    border: "border-violet-300",
    glow: "shadow-violet-200/70",
    bar: "bg-violet-500",
    pill: "bg-violet-100 text-violet-800",
  },
];

interface DetectiveCardProps {
  head: HeadReport;
  matchesFinalChoice: boolean;
  selectedBet: string | null;
  isHovered: boolean;
  onToggleSleep: (headNum: number) => void;
  onHover: (headNum: number | null) => void;
  onSelectBet: (word: string) => void;
}

export function DetectiveCard({
  head,
  matchesFinalChoice,
  selectedBet,
  isHovered,
  onToggleSleep,
  onHover,
  onSelectBet,
}: DetectiveCardProps) {
  const theme = HEAD_THEMES[(head.head - 1) % HEAD_THEMES.length];
  const sleeping = head.sleeping;

  return (
    <div
      onMouseEnter={() => onHover(head.head)}
      onMouseLeave={() => onHover(null)}
      className={`relative rounded-3xl border-2 p-3.5 transition-all duration-200 ${
        sleeping
          ? "border-dashed border-slate-300 bg-slate-100/80 opacity-75"
          : `bg-white ${theme.border} ${
              isHovered ? "-translate-y-1 shadow-xl " + theme.glow : "shadow-md"
            }`
      } ${matchesFinalChoice && !sleeping ? "ring-4 ring-emerald-400/50" : ""}`}
    >
      {/* This does not make a head the winner: it simply agrees with the final model. */}
      {matchesFinalChoice && !sleeping && (
        <div className="absolute -top-3 left-1/2 -translate-x-1/2 flex items-center gap-1 rounded-full bg-emerald-500 px-2.5 py-0.5 text-[11px] font-extrabold text-white shadow">
          <Sparkles className="h-3 w-3" /> Matches model
        </div>
      )}

      {/* Header row */}
      <div className="flex items-center justify-between gap-2 mb-2">
        <div className="flex items-center gap-1.5">
          <span className={`rounded-full px-2 py-0.5 text-[11px] font-extrabold ${theme.pill}`}>
            {theme.badge}
          </span>
          <span className="font-display text-sm font-bold text-slate-800">{theme.name}</span>
        </div>
        <button
          type="button"
          onClick={() => onToggleSleep(head.head)}
          title={sleeping ? "Wake this attention head" : "Put this attention head to sleep"}
          className={`toy-btn flex items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-extrabold border ${
            sleeping
              ? "bg-rose-100 text-rose-700 border-rose-200 hover:bg-rose-200"
              : "bg-slate-100 text-slate-700 border-slate-200 hover:bg-indigo-100 hover:text-indigo-700"
          }`}
        >
          {sleeping ? <Sun className="h-3 w-3" /> : <Moon className="h-3 w-3" />}
          {sleeping ? "Wake" : "Nap"}
        </button>
      </div>

      {/* Expressive Character SVG */}
      <div className="flex justify-center my-1">
        <svg
          width="88"
          height="78"
          viewBox="0 0 96 86"
          className={!sleeping ? "animate-float-slow" : ""}
        >
          {/* Halo background */}
          <circle cx="48" cy="46" r="34" fill={sleeping ? "#E2E8F0" : theme.bg} />

          {/* Cute ears / antenna */}
          {head.head === 1 && (
            <polygon points="24,26 32,8 40,22" fill={theme.body} stroke="#1E293B" strokeWidth="2.5" />
          )}
          {head.head === 2 && (
            <path d="M48 18 C48 6, 62 6, 56 18" fill="#34D399" stroke="#1E293B" strokeWidth="2.5" />
          )}
          {head.head === 3 && (
            <circle cx="48" cy="12" r="5" fill="#FBBF24" stroke="#1E293B" strokeWidth="2.5" />
          )}
          {head.head === 4 && (
            <>
              <circle cx="26" cy="22" r="8" fill={theme.body} stroke="#1E293B" strokeWidth="2.5" />
              <circle cx="70" cy="22" r="8" fill={theme.body} stroke="#1E293B" strokeWidth="2.5" />
            </>
          )}
          {head.head === 5 && (
            <polygon points="48,6 52,16 62,16 54,22 57,31 48,25 39,31 42,22 34,16 44,16" fill="#FDE047" stroke="#1E293B" strokeWidth="2" />
          )}

          {/* Character Head */}
          <rect
            x="20"
            y="20"
            width="56"
            height="50"
            rx="22"
            fill={sleeping ? "#94A3B8" : theme.body}
            stroke="#1E293B"
            strokeWidth="3"
          />

          {/* Cheeks */}
          {!sleeping && (
            <>
              <circle cx="29" cy="50" r="4" fill="#FDA4AF" opacity="0.7" />
              <circle cx="67" cy="50" r="4" fill="#FDA4AF" opacity="0.7" />
            </>
          )}

          {/* Eyes */}
          {sleeping ? (
            <>
              <path d="M32 42 Q37 47 42 42" stroke="#1E293B" strokeWidth="3" fill="none" strokeLinecap="round" />
              <path d="M54 42 Q59 47 64 42" stroke="#1E293B" strokeWidth="3" fill="none" strokeLinecap="round" />
              <text x="68" y="22" fontSize="13" fontWeight="900" fill="#4F46E5" className="animate-zzz-drift">
                Zzz
              </text>
            </>
          ) : (
            <>
              <circle cx="37" cy="41" r="5" fill="#1E293B" />
              <circle cx="59" cy="41" r="5" fill="#1E293B" />
              <circle cx="39" cy="39" r="1.8" fill="#FFFFFF" />
              <circle cx="61" cy="39" r="1.8" fill="#FFFFFF" />
            </>
          )}

          {/* Mouth */}
          {sleeping ? (
            <ellipse cx="48" cy="56" rx="4" ry="2.8" fill="#1E293B" />
          ) : (
            <path
              d="M39 54 Q48 63 57 54"
              stroke="#1E293B"
              strokeWidth="3"
              fill="none"
              strokeLinecap="round"
            />
          )}
        </svg>
      </div>

      {/* Speech Bubble */}
      <div
        className={`relative rounded-2xl px-3 py-2 border ${
          sleeping
            ? "bg-slate-200/70 border-slate-300 text-slate-500"
            : "bg-indigo-50/80 border-indigo-200 text-slate-900"
        }`}
      >
        <div className="flex items-center justify-between gap-1">
          <span className="font-display text-base font-bold truncate">
            {sleeping ? "Zzz..." : formatTokenLabel(head.top_word)}
          </span>
          <span className="text-[10px] font-extrabold text-indigo-700 shrink-0">head score {head.probability}%</span>
        </div>
        <div className="h-1.5 w-full rounded-full bg-white/90 mt-1.5 overflow-hidden">
          <div
            className={`h-full rounded-full transition-all duration-300 ${
              sleeping ? "bg-slate-400" : theme.bar
            }`}
            style={{ width: `${Math.min(100, head.probability)}%` }}
          />
        </div>
      </div>

      {/* Looked-at Clue (Readable Sentence) */}
      <div className="mt-2 flex items-start gap-1.5 text-xs text-slate-600 min-h-[32px]">
        <Eye className="h-3.5 w-3.5 shrink-0 text-slate-400 mt-0.5" />
        {sleeping ? (
          <span>{theme.name} is napping across all 4 layers.</span>
        ) : (
          <span className="leading-snug">
            {theme.name} looked at{" "}
            <b className="text-slate-900">&ldquo;{head.looked_at_word}&rdquo;</b> (
            {head.attention_strength}%) and votes{" "}
            <b className="text-indigo-700">&ldquo;{formatTokenLabel(head.top_word)}&rdquo;</b>.
          </span>
        )}
      </div>

      {/* These are the head's own readout, not final-model probabilities. */}
      {!sleeping && head.top_candidates.length > 0 && (
        <div className="mt-2">
          <p className="mb-1 text-[10px] font-bold text-slate-500">This head&apos;s ideas</p>
          <div className="flex flex-wrap gap-1">
          {head.top_candidates.map((cand) => {
            const isBet = selectedBet === cand.word;
            return (
              <button
                key={cand.word}
                type="button"
                onClick={() => onSelectBet(cand.word)}
                className={`toy-btn rounded-full px-2 py-0.5 text-[11px] font-bold border ${
                  isBet
                    ? "bg-amber-300 border-amber-500 text-amber-950 shadow-sm"
                    : "bg-slate-50 border-slate-200 text-slate-700 hover:bg-amber-50 hover:border-amber-300"
                }`}
              >
                {formatTokenLabel(cand.word)} {cand.probability}%
              </button>
            );
          })}
          </div>
        </div>
      )}
    </div>
  );
}
