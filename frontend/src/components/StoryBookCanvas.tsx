"use client";

import React from "react";
import { AlertCircle, BookOpen, EyeOff, Sparkles } from "lucide-react";
import { HeadReport } from "@/lib/api";
import { HEAD_THEMES } from "./DetectiveAvatar";

interface StoryBookCanvasProps {
  story: string;
  previewPrompt?: string;
  tokens: string[];
  unknownWords?: string[];
  heads: HeadReport[];
  hoveredHead: number | null;
  allHeadsSleeping: boolean;
  speakingIndex: number | null;
}

export function StoryBookCanvas({
  story,
  previewPrompt,
  tokens,
  unknownWords = [],
  heads,
  hoveredHead,
  allHeadsSleeping,
  speakingIndex,
}: StoryBookCanvasProps) {
  const tokensMatchStory =
    tokens.length > 0 && (previewPrompt === undefined || previewPrompt.trim() === story.trim());
  const displayTokens = tokensMatchStory ? tokens : story.trim().split(/\s+/);
  const unknownSet = new Set(unknownWords.map((w) => w.toLowerCase()));
  const activeHeadObj =
    hoveredHead !== null ? heads.find((h) => h.head === hoveredHead && !h.sleeping) : null;
  const theme = hoveredHead !== null ? HEAD_THEMES[(hoveredHead - 1) % HEAD_THEMES.length] : null;

  return (
    <div className="rounded-3xl border-2 border-amber-300 bg-gradient-to-br from-amber-50/90 via-white to-sky-50/70 p-4 shadow-md">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-2.5">
        <div className="flex items-center gap-2">
          <span className="flex h-7 w-7 items-center justify-center rounded-xl bg-amber-400 text-white shadow-sm">
            <BookOpen className="h-4 w-4" />
          </span>
          <span className="font-display text-base font-bold text-slate-800">Story Book</span>
        </div>

        {allHeadsSleeping ? (
          <span className="flex items-center gap-1 rounded-full bg-rose-100 border border-rose-300 px-3 py-0.5 text-xs font-extrabold text-rose-700">
            <EyeOff className="h-3.5 w-3.5" /> Attention OFF — Only Last Word Visible!
          </span>
        ) : activeHeadObj && theme ? (
          <span
            className="flex items-center gap-1 rounded-full px-3 py-0.5 text-xs font-extrabold border"
            style={{ backgroundColor: theme.bg, borderColor: theme.body, color: "#1E293B" }}
          >
            <Sparkles className="h-3.5 w-3.5" /> {theme.name} is focused on &ldquo;
            {activeHeadObj.looked_at_word}&rdquo; ({activeHeadObj.attention_strength}%)
          </span>
        ) : (
          <span className="text-xs font-semibold text-slate-500">
            Hover any Detective below to spotlight which story words they look at
          </span>
        )}
      </div>

      <div className="min-h-[84px] rounded-2xl border-2 border-dashed border-amber-300/90 bg-white/95 p-4 text-lg leading-9 font-semibold text-slate-800">
        {displayTokens.map((tok, idx) => {
          const isPunct = /^[.,!?;:]$/.test(tok);
          const isLast = idx === displayTokens.length - 1;
          const prevTok = idx > 0 ? displayTokens[idx - 1] : ".";
          const shouldCap = idx === 0 || /^[.!?]$/.test(prevTok);
          const display = shouldCap
            ? tok.charAt(0).toUpperCase() + tok.slice(1)
            : tok === "i"
            ? "I"
            : tok;

          let extraClass = "";
          let inlineStyle: React.CSSProperties | undefined;

          if (speakingIndex !== null && idx === speakingIndex) {
            extraClass = "bg-emerald-300 text-emerald-950 scale-105 shadow-sm px-1.5";
          } else if (allHeadsSleeping) {
            if (!isLast) {
              extraClass = "opacity-25 line-through grayscale";
            } else {
              extraClass =
                "bg-rose-100 text-rose-900 border-2 border-rose-300 px-2 font-extrabold";
            }
          } else if (activeHeadObj && theme) {
            const w = activeHeadObj.token_attentions[idx] ?? 0;
            const isPeak = idx === activeHeadObj.looked_at_index;
            if (w > 2) {
              const alpha = Math.min(0.85, w / 42);
              inlineStyle = {
                backgroundColor: `rgba(66, 99, 235, ${alpha.toFixed(2)})`,
                color: alpha > 0.45 ? "#FFFFFF" : "#1E293B",
              };
            }
            if (isPeak) {
              extraClass = "ring-2 ring-amber-500 font-extrabold px-1.5";
            } else if (unknownSet.has(tok.toLowerCase())) {
              extraClass = "border-b-2 border-dashed border-amber-500 bg-amber-100/80 text-amber-950";
            }
          }

          return (
            <span
              key={`${idx}-${tok}`}
              style={inlineStyle}
              title={
                unknownSet.has(tok.toLowerCase())
                  ? `"${tok}" is outside the 4,096-word storybook (<unk>)`
                  : allHeadsSleeping
                  ? isLast
                    ? "Only token visible without attention"
                    : "Invisible when all heads sleep"
                  : activeHeadObj
                  ? `${theme?.name} attention: ${activeHeadObj.token_attentions[idx] ?? 0}% (Layer 4 value-norm weighted)`
                  : undefined
              }
              className={`inline-block rounded-lg transition-all duration-150 ${
                isPunct ? "-ml-1 mr-1 px-0.5" : "mx-0.5 px-1"
              } ${extraClass}`}
            >
              {display}
            </span>
          );
        })}
      </div>

      {unknownWords.length > 0 && (
        <div className="mt-2.5 flex items-center gap-2 rounded-xl border border-amber-300 bg-amber-50 px-3 py-1.5 text-xs font-bold text-amber-900">
          <AlertCircle className="h-4 w-4 text-amber-600 shrink-0" />
          <span>
            New word{unknownWords.length > 1 ? "s" : ""} outside my 4,096-word storybook (
            <b>{unknownWords.join(", ")}</b>) — mapped to <code>&lt;unk&gt;</code>, so I&apos;ll
            guess from the other words!
          </span>
        </div>
      )}
    </div>
  );
}
