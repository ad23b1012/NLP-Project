"use client";

import React from "react";
import { BookOpen, Eye, Sparkles, Trophy } from "lucide-react";
import { HeadReport, WordCandidate, formatTokenLabel } from "@/lib/api";
import { HEAD_THEMES } from "./DetectiveAvatar";

interface PredictionJourneyProps {
  mode: "transformer" | "ngram";
  heads: HeadReport[];
  candidates: WordCandidate[];
  ready: boolean;
}

export function PredictionJourney({ mode, heads, candidates, ready }: PredictionJourneyProps) {
  const activeHeads = heads.filter((head) => !head.sleeping);
  const clueHeads = activeHeads.slice(0, 3);
  const winner = candidates[0];

  return (
    <section
      aria-label="How the AI chooses the next word"
      className="rounded-3xl border-2 border-violet-200 bg-gradient-to-r from-violet-50 via-white to-emerald-50 p-4 shadow-sm"
    >
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="font-display text-lg font-bold text-slate-900">How the AI makes one word choice</h2>
          <p className="text-xs font-semibold text-slate-600">
            {mode === "transformer"
              ? "Heads find different clues; all four layers then combine them into one full-model score."
              : "The Dice Book counts word-pattern clues from its storybook."}
          </p>
        </div>
        <span className="rounded-full border border-violet-200 bg-white px-3 py-1 text-xs font-extrabold text-violet-800">
          {ready ? "Live clue trail" : "Finding clues…"}
        </span>
      </div>

      <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
        <div className="rounded-2xl border border-sky-200 bg-white/90 p-3">
          <div className="mb-2 flex items-center gap-2 text-sky-800">
            <span className="flex h-7 w-7 items-center justify-center rounded-xl bg-sky-100 font-display text-sm font-bold">1</span>
            <BookOpen className="h-4 w-4" />
            <span className="text-sm font-extrabold">Read the story</span>
          </div>
          <p className="text-xs font-semibold text-slate-600">
            First, the AI turns the story into little word pieces it can look at.
          </p>
        </div>

        <div className="rounded-2xl border border-amber-200 bg-white/90 p-3">
          <div className="mb-2 flex items-center gap-2 text-amber-800">
            <span className="flex h-7 w-7 items-center justify-center rounded-xl bg-amber-100 font-display text-sm font-bold">2</span>
            <Eye className="h-4 w-4" />
            <span className="text-sm font-extrabold">Heads find clues</span>
          </div>
          {clueHeads.length > 0 ? (
            <div className="flex flex-wrap gap-1.5" aria-live="polite">
              {clueHeads.map((head) => {
                const theme = HEAD_THEMES[(head.head - 1) % HEAD_THEMES.length];
                return (
                  <span
                    key={head.head}
                    className="rounded-full px-2 py-1 text-xs font-extrabold"
                    style={{ backgroundColor: theme.bg, color: "#1E293B" }}
                  >
                    {theme.name} attends to “{formatTokenLabel(head.looked_at_word)}”
                  </span>
                );
              })}
            </div>
          ) : (
            <p className="text-xs font-semibold text-slate-600">The clue detectives are getting ready.</p>
          )}
        </div>

        <div className="rounded-2xl border border-emerald-200 bg-white/90 p-3">
          <div className="mb-2 flex items-center gap-2 text-emerald-800">
            <span className="flex h-7 w-7 items-center justify-center rounded-xl bg-emerald-100 font-display text-sm font-bold">3</span>
            <Trophy className="h-4 w-4" />
            <span className="text-sm font-extrabold">Full model ranks words</span>
          </div>
          {winner ? (
            <div className="flex items-center gap-2" aria-live="polite">
              <Sparkles className="h-5 w-5 shrink-0 text-emerald-600" />
              <p className="text-xs font-semibold text-slate-700">
                The complete {mode === "transformer" ? "Transformer" : "Dice Book"} ranks
                <b className="text-emerald-800"> {formatTokenLabel(winner.word)}</b> #1 ({winner.probability}%),
                so deterministic mode adds it. A single head does not choose the word by itself.
              </p>
            </div>
          ) : (
            <p className="text-xs font-semibold text-slate-600">The full model is ranking its next-word scores.</p>
          )}
        </div>
      </div>
    </section>
  );
}
